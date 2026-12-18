"""management.id 기반 의존관계 레지스트리 무결성 검사 스크립트 (CI 전용 포팅본).

원본: 외부 scripts/build_registry.py와 스캔/그래프 구축 로직은 같고, CI용으로 다음을 바꿨다.
  1. PROMPT_ROOT를 "이 저장소의 루트 기준"으로 변경 (원본은 사용자 로컬 폴더 구조 전용 경로).
  2. registry.json 산출물을 쓰지 않는다 — CI는 참조 무결성만 확인하면 되므로 저장소 파일도,
     고정 경로 임시 파일도 만들지 않는다.
  3. 아래 문제 중 하나라도 있으면 종료 코드 1로 실패한다(원본은 깨진 참조가 있어도 0).

검사 정책 (검사 대상 = nodes.py가 읽는 일반 프롬프트 JSON, validate_prompts.py의 스키마 검사
대상과 같은 범위. _archived/_template 및 slot_taxonomy/slot_templates/slot_presets 제외):
  - 검사 대상 파일이 0개면 실패 (경로 오류로 아무것도 안 보고 PASS하는 것 방지)
  - JSON 파싱 실패 / 최상위가 객체가 아님 → 실패
  - management 누락 또는 객체가 아님 → 실패 (현재 대상 전 파일에 부여되어 있음)
  - management.id가 문자열이 아니거나 공백뿐 → 실패
  - 같은 management.id가 둘 이상 → 관련 경로 전부 보고하고 실패 (뒤 파일이 앞 파일을
    덮어써서 깨진 의존성까지 가려지던 문제 방지)
  - dependencies가 배열이 아님 / 항목이 객체가 아님 / 항목 id·relation이 비어 있거나 문자열이 아님 → 실패
  - dependencies가 존재하지 않는 id를 가리킴(끊긴 참조) → 실패
"""
import json
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
# 이 스크립트는 <repo_root>/.github/scripts/build_registry.py에 위치.
REPO_ROOT = os.path.realpath(os.path.join(SCRIPT_DIR, "..", ".."))
PROMPT_ROOT = os.path.join(REPO_ROOT, "prompts")

EXCLUDED_TOP = {"_template", "_archived"}
MANAGED = {"slot_taxonomy", "slot_templates", "slot_presets"}


def _nonempty_str(value):
    return isinstance(value, str) and value.strip() != ""


def iter_target_files(prompt_root):
    for dirpath, dirnames, filenames in os.walk(prompt_root):
        dirnames.sort()
        rel_root = os.path.relpath(dirpath, prompt_root)
        top = rel_root.split(os.sep)[0] if rel_root != "." else None
        if top in EXCLUDED_TOP:
            dirnames[:] = []
            continue
        if os.path.basename(dirpath) in MANAGED:
            continue
        for f in sorted(filenames):
            if f.lower().endswith(".json"):
                p = os.path.join(dirpath, f)
                yield p, os.path.relpath(p, prompt_root).replace(os.sep, "/")


def scan_entries(prompt_root):
    """(entries, errors, scanned_count). entries: id -> 항목, errors: 사람이 읽을 문자열 목록."""
    entries = {}
    paths_by_id = {}
    errors = []
    scanned = 0

    for p, rel in iter_target_files(prompt_root):
        scanned += 1
        try:
            with open(p, "r", encoding="utf-8") as fh:
                d = json.load(fh)
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            errors.append(f"{rel}: JSON 파싱 실패: {e}")
            continue
        if not isinstance(d, dict):
            errors.append(f"{rel}: 최상위가 객체가 아님 ({type(d).__name__})")
            continue

        m = d.get("management")
        if m is None:
            errors.append(f"{rel}: management 누락")
            continue
        if not isinstance(m, dict):
            errors.append(f"{rel}: management가 객체가 아님 ({type(m).__name__})")
            continue

        id_ = m.get("id")
        if not _nonempty_str(id_):
            errors.append(f"{rel}: management.id가 비어 있거나 문자열이 아님 ({id_!r})")
            continue

        deps = m.get("dependencies", [])
        if not isinstance(deps, list):
            errors.append(f"{rel}: management.dependencies가 배열이 아님 ({type(deps).__name__})")
            deps = []
        valid_deps = []
        for i, dep in enumerate(deps):
            if not isinstance(dep, dict):
                errors.append(f"{rel}: dependencies[{i}]가 객체가 아님 ({dep!r})")
                continue
            if not _nonempty_str(dep.get("id")):
                errors.append(f"{rel}: dependencies[{i}].id가 비어 있거나 문자열이 아님 ({dep.get('id')!r})")
                continue
            if not _nonempty_str(dep.get("relation")):
                errors.append(f"{rel}: dependencies[{i}].relation이 비어 있거나 문자열이 아님 ({dep.get('relation')!r})")
                continue
            valid_deps.append(dep)

        paths_by_id.setdefault(id_, []).append(rel)
        if id_ in entries:
            continue  # 중복 id는 아래에서 전부 보고. 앞 항목을 덮어쓰지 않는다.
        entries[id_] = {
            "path": rel,
            "name": d.get("name"),
            "model": d.get("model"),
            "category": d.get("category"),
            "status": m.get("status"),
            "dependencies": valid_deps,
        }

    for id_, paths in paths_by_id.items():
        if len(paths) > 1:
            errors.append(f"management.id 중복 {id_}: " + ", ".join(paths))

    return entries, errors, scanned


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


def run(prompt_root):
    """검사 실행 후 종료 코드(0/1)를 돌려준다."""
    entries, errors, scanned = scan_entries(prompt_root)
    registry, broken = build_registry(entries)

    print(f"레지스트리 검사: 대상 파일 {scanned}개, 등록 항목 {len(registry)}개, "
          f"메타데이터 오류 {len(errors)}개, 깨진 참조 {len(broken)}개")

    failed = False
    if scanned == 0:
        print(f"  [FAIL] 검사 대상 JSON이 0개 — 경로 확인 필요: {prompt_root}")
        failed = True
    for e in errors:
        print(f"  [FAIL] {e}")
        failed = True
    for b in broken:
        print(f"  [FAIL] {b['from_path']} -> 존재하지 않는 id {b['to_id']} ({b['relation']})")
        failed = True

    if not failed:
        print("참조 무결성 PASS.")
    return 1 if failed else 0


def main():
    return run(PROMPT_ROOT)


if __name__ == "__main__":
    sys.exit(main())
