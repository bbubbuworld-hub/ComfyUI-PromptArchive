"""management.id 기반 의존관계 레지스트리 무결성 검사 스크립트 (CI 전용 포팅본).

원본: 외부 scripts/build_registry.py와 스캔/그래프 구축 로직은 동일하되 두 가지만 바꿨다.
  1. PROMPT_ROOT를 "이 저장소의 루트 기준"으로 변경 (원본은 사용자 로컬 폴더 구조 전용 경로).
  2. REGISTRY_PATH를 저장소 안이 아니라 임시 디렉터리로 돌려서, 이 검사가 저장소 파일을
     생성/수정하지 않도록 함(CI는 참조 무결성만 확인하면 되고 registry.json 자체를 커밋할
     필요는 없음).
또한 원본은 깨진 참조가 있어도 종료 코드가 0이었는데, CI에서는 깨진 참조 발견 시 실패해야
하므로 main() 끝에 sys.exit(1 if broken else 0)을 추가했다.
"""
import json
import os
import sys
import tempfile

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
# 이 스크립트는 <repo_root>/.github/scripts/build_registry.py에 위치.
REPO_ROOT = os.path.realpath(os.path.join(SCRIPT_DIR, "..", ".."))
PROMPT_ROOT = os.path.join(REPO_ROOT, "prompts")
REGISTRY_PATH = os.path.join(tempfile.gettempdir(), "promptarchive-ci-registry.json")

EXCLUDED_TOP = {"_template", "_archived"}
MANAGED = {"slot_taxonomy", "slot_templates", "slot_presets"}


def scan_entries():
    entries = {}
    for dirpath, dirnames, filenames in os.walk(PROMPT_ROOT):
        rel_root = os.path.relpath(dirpath, PROMPT_ROOT)
        top = rel_root.split(os.sep)[0] if rel_root != "." else None
        if top in EXCLUDED_TOP:
            dirnames[:] = []
            continue
        if os.path.basename(dirpath) in MANAGED:
            continue

        for f in filenames:
            if not f.lower().endswith(".json"):
                continue
            p = os.path.join(dirpath, f)
            rel = os.path.relpath(p, PROMPT_ROOT).replace(os.sep, "/")
            with open(p, "r", encoding="utf-8") as fh:
                d = json.load(fh)

            m = d.get("management")
            if not m:
                continue

            entries[m["id"]] = {
                "path": rel,
                "name": d.get("name"),
                "model": d.get("model"),
                "category": d.get("category"),
                "status": m.get("status"),
                "dependencies": m.get("dependencies", []),
            }
    return entries


def build_registry(entries):
    referenced_by = {id_: [] for id_ in entries}
    broken = []

    for id_, entry in entries.items():
        for dep in entry["dependencies"]:
            target = dep.get("id")
            relation = dep.get("relation")
            if target not in entries:
                broken.append({
                    "from_id": id_, "from_path": entry["path"],
                    "to_id": target, "relation": relation,
                })
                continue
            referenced_by[target].append({
                "from_id": id_, "from_path": entry["path"], "relation": relation,
            })

    registry = {}
    for id_, entry in entries.items():
        superseded_by = [
            r["from_path"] for r in referenced_by[id_] if r["relation"] == "supersedes"
        ]
        registry[id_] = dict(entry, referenced_by=referenced_by[id_], superseded_by=superseded_by)

    return registry, broken


def main():
    entries = scan_entries()
    registry, broken = build_registry(entries)

    out = {
        "generated_note": "CI 검사용 임시 산출물 — 저장소에 커밋되지 않음",
        "total_entries": len(registry),
        "broken_reference_count": len(broken),
        "broken_references": broken,
        "registry": registry,
    }
    with open(REGISTRY_PATH, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"레지스트리 검사 완료: {len(registry)}개 항목, 깨진 참조 {len(broken)}개")
    print(f"(임시 산출물: {REGISTRY_PATH})")
    if broken:
        for b in broken:
            print(f"  [FAIL] {b['from_path']} -> 존재하지 않는 id {b['to_id']} ({b['relation']})")
    else:
        print("참조 무결성 PASS.")

    sys.exit(1 if broken else 0)


if __name__ == "__main__":
    main()
