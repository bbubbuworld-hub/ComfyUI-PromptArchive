"""ComfyUI-PromptArchive 프롬프트 JSON 검사 스크립트 (CI 전용 포팅본).

원본: 외부 scripts/validate_prompts.py (사용자 로컬 claude_project/scripts/)와 로직은
동일하되, PROMPT_ROOT만 "이 저장소의 루트 기준"으로 바꿨다 — 원본은 사용자 로컬 폴더
구조(claude_project/scripts/ + claude_project/ComfyUI/custom_nodes/ComfyUI-PromptArchive/)
전용 경로라 실제 GitHub 저장소(= 이 custom node 폴더 자체가 루트)에서는 그대로 쓸 수 없다.
파일을 생성/수정하지 않는 순수 읽기 전용 검사이며 Python 표준 라이브러리만 사용한다.

규칙 목록: docs/SLOT_VALIDATION_RULES.md, prompts/공용/slot_taxonomy/validation_rules.json 참고.
"""
import json
import os
import re
import sys

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
# 이 스크립트는 <repo_root>/.github/scripts/validate_prompts.py에 위치하므로
# repo_root는 두 단계 위(os.path.join이라 Windows/Linux 양쪽에서 동일하게 동작).
REPO_ROOT = os.path.realpath(os.path.join(SCRIPT_DIR, "..", ".."))
PROMPT_ROOT = os.path.join(REPO_ROOT, "prompts")

REQUIRED_FIELDS = [
    "name", "model", "category", "positive", "negative",
    "tags", "settings", "notes", "source", "created",
]

# nodes.py가 참조하지 않는 관리용 폴더 — 프롬프트 스키마 검사 대상에서 제외
MANAGED_FOLDERS = {"slot_taxonomy", "slot_templates", "slot_presets"}
EXCLUDED_TOP_FOLDERS = {"_template", "_archived"}

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _load_theme_backdrop_index():
    """theme_family -> backdrop_phrases 매핑 (sub_theme의 suppress_parent_backdrop_phrases 대조용).
    PROMPT_ROOT 정의 이후, main() 호출 이전에 모듈 로드 시점에 한 번만 실행된다."""
    index = {}
    theme_dir = os.path.join(PROMPT_ROOT, "공용", "theme")
    if not os.path.isdir(theme_dir):
        return index
    for filename in os.listdir(theme_dir):
        if not filename.lower().endswith(".json"):
            continue
        try:
            with open(os.path.join(theme_dir, filename), "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError):
            continue
        family = data.get("slot", {}).get("theme_family")
        if family:
            index[family] = data.get("backdrop_phrases") or []
    return index


_THEME_BACKDROP_INDEX = _load_theme_backdrop_index()


def iter_prompt_files():
    for root, dirs, filenames in os.walk(PROMPT_ROOT):
        rel_root = os.path.relpath(root, PROMPT_ROOT)
        top = rel_root.split(os.sep)[0] if rel_root != "." else None

        if top in EXCLUDED_TOP_FOLDERS:
            dirs[:] = []
            continue

        if os.path.basename(root) in MANAGED_FOLDERS:
            continue

        for filename in filenames:
            if filename.lower().endswith(".json"):
                yield os.path.join(root, filename)


def check_file(path):
    errors = []
    warnings = []

    rel_path = os.path.relpath(path, PROMPT_ROOT).replace(os.sep, "/")
    parts = rel_path.split("/")
    top_folder = parts[0]
    parent_folder = parts[-2] if len(parts) >= 2 else None

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        errors.append(f"JSON 파싱 실패: {e}")
        return errors, warnings, None

    for field in REQUIRED_FIELDS:
        if field not in data:
            errors.append(f"필수 필드 누락: {field}")

    if "model" in data:
        expected_model = "공용" if top_folder == "공용" else top_folder
        if data["model"] != expected_model:
            errors.append(f"model 필드({data['model']!r})가 상위 폴더({expected_model!r})와 불일치")

    if "category" in data and parent_folder and data["category"] != parent_folder:
        errors.append(f"category 필드({data['category']!r})가 상위 폴더({parent_folder!r})와 불일치")

    if parent_folder == "theme" and top_folder == "공용" and data.get("model") != "공용":
        errors.append("공용 theme인데 model이 '공용'이 아님")

    created = data.get("created")
    if created is not None and not DATE_RE.match(str(created)):
        errors.append(f"created 날짜 형식 오류: {created!r}")

    if parent_folder != "negative" and not data.get("positive"):
        errors.append("positive가 비어 있음")

    if parent_folder == "negative" and not data.get("negative"):
        errors.append("negative 카테고리인데 negative 필드가 비어 있음")

    if "tags" in data and not isinstance(data["tags"], list):
        errors.append("tags가 배열이 아님")

    tags = data.get("tags") or []
    name = data.get("name") or ""
    looks_slot_related = any(t in ("slot", "social-casino") for t in tags) or "slot" in name.lower()
    if looks_slot_related and "slot" not in data:
        warnings.append("슬롯 관련으로 보이는데 slot 객체 없음")

    slot = data.get("slot")
    if isinstance(slot, dict):
        if slot.get("asset_role") == "symbol" and not slot.get("symbol_tier"):
            warnings.append("asset_role=symbol인데 symbol_tier 없음")
        if slot.get("symbol_tier") == "special" and not slot.get("special_type"):
            warnings.append("symbol_tier=special인데 special_type 없음")

    if parent_folder == "negative":
        notes = data.get("notes") or ""
        if "미사용" not in notes and "연결" not in notes:
            warnings.append("negative notes에 워크플로우 연결 여부 기록 없음")

    if parent_folder == "sub_theme" and isinstance(slot, dict):
        requested = slot.get("suppress_parent_backdrop_phrases") or []
        if requested:
            family = slot.get("theme_family")
            allowed = _THEME_BACKDROP_INDEX.get(family, [])
            unmatched = [p for p in requested if p not in allowed]
            if unmatched:
                warnings.append(
                    f"suppress_parent_backdrop_phrases 중 부모 theme(backdrop_phrases)에 없는 항목: {unmatched}"
                )

    return errors, warnings, data


def main():
    seen_names = {}
    seen_positives = {}
    all_errors = {}
    all_warnings = {}

    for path in iter_prompt_files():
        errors, warnings, data = check_file(path)
        rel_path = os.path.relpath(path, PROMPT_ROOT).replace(os.sep, "/")

        if data:
            parts = rel_path.split("/")
            top_folder = parts[0]
            parent_folder = parts[-2] if len(parts) >= 2 else None

            name = data.get("name")
            if name:
                key = (top_folder, parent_folder, name)
                if key in seen_names:
                    errors.append(f"동일 name 중복: {seen_names[key]}")
                else:
                    seen_names[key] = rel_path

            positive = data.get("positive")
            if positive:
                pkey = (top_folder, parent_folder, positive)
                if pkey in seen_positives:
                    warnings.append(f"동일 positive 중복: {seen_positives[pkey]}")
                else:
                    seen_positives[pkey] = rel_path

        if errors:
            all_errors[rel_path] = errors
        if warnings:
            all_warnings[rel_path] = warnings

    total = len(list(iter_prompt_files()))
    print(f"검사 대상 파일: {total}개")
    print(f"FAIL: {len(all_errors)}개 파일 / WARNING: {len(all_warnings)}개 파일\n")

    for rel_path, errors in all_errors.items():
        print(f"[FAIL] {rel_path}")
        for e in errors:
            print(f"  - {e}")

    for rel_path, warnings in all_warnings.items():
        print(f"[WARN] {rel_path}")
        for w in warnings:
            print(f"  - {w}")

    if not all_errors:
        print("\n필수 검사 전부 PASS.")

    sys.exit(1 if all_errors else 0)


if __name__ == "__main__":
    main()
