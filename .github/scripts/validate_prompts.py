"""ComfyUI-PromptArchive 프롬프트 JSON 검사 스크립트 (CI 전용 포팅본).

원본: 외부 scripts/validate_prompts.py (사용자 로컬 claude_project/scripts/)의 규칙을 기반으로,
PROMPT_ROOT를 "이 저장소의 루트 기준"으로 바꾸고 CI용으로 다음 두 단계로 나눴다.

1. JSON 파싱 검사 — prompts/ 아래 모든 .json (slot_taxonomy/slot_templates/_archived 등 포함).
   이 파일들은 노드 드롭다운에 안 나오더라도 문법이 깨지면 안 되므로 파싱만 확인한다.
2. 일반 프롬프트 스키마 검사 — nodes.py가 읽는 프롬프트 JSON만 (위 관리/보관 폴더 제외).
   필수 필드, 자료형, 폴더-필드 일치, 실제 존재하는 날짜 등을 파일별로 보고한다.

어느 단계든 대상 파일이 0개면 실패한다(경로 오류로 아무것도 안 보고 PASS하는 것 방지).
파일을 생성/수정하지 않는 순수 읽기 전용 검사이며 Python 표준 라이브러리만 사용한다.

규칙 목록: docs/SLOT_VALIDATION_RULES.md, prompts/공용/slot_taxonomy/validation_rules.json 참고.
"""
import datetime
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
STRING_FIELDS = ["name", "model", "category", "positive", "negative", "notes", "source", "created"]

# nodes.py가 참조하지 않는 관리용 폴더 — 프롬프트 스키마 검사 대상에서 제외 (JSON 파싱은 함)
MANAGED_FOLDERS = {"slot_taxonomy", "slot_templates", "slot_presets"}
EXCLUDED_TOP_FOLDERS = {"_template", "_archived"}

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# nodes.py(_resolve_settings)가 실제로 읽는 settings 값의 자료형
SETTINGS_TYPES = {
    "steps": (int,),
    "cfg": (int, float),
    "sampler_name": (str,),
    "scheduler": (str,),
}

SLOT_STRING_FIELDS = [
    "domain", "theme_family", "asset_role", "symbol_tier", "special_type",
    "prompt_scope", "subtheme", "view", "composition", "readability", "complexity",
]
SLOT_STRING_LIST_FIELDS = [
    "reference_companies", "reference_traits", "materials", "visual_style",
    "palette", "usage", "suppress_parent_backdrop_phrases",
]
SLOT_BOOL_FIELDS = ["gate_allowed"]

# nodes.py가 Artwork Generator 병합 시 읽는 최상위 보조 필드
TOP_STRING_LIST_FIELDS = ["gaze_phrases", "angle_phrases", "distance_phrases", "backdrop_phrases"]
TOP_BOOL_FIELDS = ["blocks_camera_gaze", "implies_camera_contact"]

MANAGEMENT_TYPES = {
    "id": (str,),
    "version": (int,),
    "status": (str,),
    "workspace": (dict,),
    "project": (str, type(None)),
    "collection": (str, type(None)),
    "dependencies": (list,),
    "history": (list,),
    "test_results": (list,),
    "assets": (list,),
}


def _is_type(value, types):
    # bool은 int의 하위 클래스라 steps=True 같은 값이 int로 통과하지 않도록 따로 막는다.
    if isinstance(value, bool) and bool not in types:
        return False
    return isinstance(value, types)


def _is_string_list(value):
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


def _type_name(value):
    return type(value).__name__


def is_schema_target(rel_path):
    parts = rel_path.split("/")
    if parts[0] in EXCLUDED_TOP_FOLDERS:
        return False
    if len(parts) >= 2 and parts[-2] in MANAGED_FOLDERS:
        return False
    return True


def iter_json_files(prompt_root):
    """prompts/ 아래 모든 .json (rel_path는 '/' 구분)."""
    for root, dirs, filenames in os.walk(prompt_root):
        dirs.sort()
        for filename in sorted(filenames):
            if filename.lower().endswith(".json"):
                path = os.path.join(root, filename)
                yield path, os.path.relpath(path, prompt_root).replace(os.sep, "/")


def load_json(path):
    """(data, error). error가 있으면 data는 None."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f), None
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        return None, f"JSON 파싱 실패: {e}"


def build_theme_backdrop_index(prompt_root):
    """theme_family -> backdrop_phrases 매핑 (sub_theme의 suppress_parent_backdrop_phrases 대조용)."""
    index = {}
    theme_dir = os.path.join(prompt_root, "공용", "theme")
    if not os.path.isdir(theme_dir):
        return index
    for filename in sorted(os.listdir(theme_dir)):
        if not filename.lower().endswith(".json"):
            continue
        data, err = load_json(os.path.join(theme_dir, filename))
        if err or not isinstance(data, dict) or not isinstance(data.get("slot"), dict):
            continue
        family = data["slot"].get("theme_family")
        if isinstance(family, str) and family:
            phrases = data.get("backdrop_phrases")
            index[family] = phrases if isinstance(phrases, list) else []
    return index


def _check_slot(slot, errors):
    for key in SLOT_STRING_FIELDS:
        if key in slot and not isinstance(slot[key], str):
            errors.append(f"slot.{key}가 문자열이 아님 ({_type_name(slot[key])})")
    for key in SLOT_STRING_LIST_FIELDS:
        if key in slot and not _is_string_list(slot[key]):
            errors.append(f"slot.{key}가 문자열 배열이 아님 ({slot[key]!r})")
    for key in SLOT_BOOL_FIELDS:
        if key in slot and not isinstance(slot[key], bool):
            errors.append(f"slot.{key}가 true/false가 아님 ({slot[key]!r})")


def _check_management(m, errors):
    for key, types in MANAGEMENT_TYPES.items():
        if key in m and not _is_type(m[key], types):
            errors.append(f"management.{key} 자료형 오류 ({_type_name(m[key])})")
    if "id" in m and isinstance(m["id"], str) and not m["id"].strip():
        errors.append("management.id가 비어 있음")
    deps = m.get("dependencies")
    if isinstance(deps, list):
        for i, dep in enumerate(deps):
            if not isinstance(dep, dict):
                errors.append(f"management.dependencies[{i}]가 객체가 아님")
                continue
            for key in ("id", "relation"):
                if not isinstance(dep.get(key), str) or not dep[key].strip():
                    errors.append(f"management.dependencies[{i}].{key}가 비어 있거나 문자열이 아님")


def check_data(data, rel_path, theme_index=None):
    """이미 로드된 JSON 데이터를 스키마 검사한다. (errors, warnings)."""
    errors = []
    warnings = []

    parts = rel_path.split("/")
    top_folder = parts[0]
    parent_folder = parts[-2] if len(parts) >= 2 else None

    if not isinstance(data, dict):
        errors.append(f"최상위가 객체가 아님 ({_type_name(data)})")
        return errors, warnings

    for field in REQUIRED_FIELDS:
        if field not in data:
            errors.append(f"필수 필드 누락: {field}")

    for field in STRING_FIELDS:
        if field in data and not isinstance(data[field], str):
            errors.append(f"{field}가 문자열이 아님 ({_type_name(data[field])})")

    def s(field):
        value = data.get(field)
        return value if isinstance(value, str) else ""

    if "name" in data and isinstance(data["name"], str) and not data["name"].strip():
        errors.append("name이 비어 있음")

    if isinstance(data.get("model"), str):
        expected_model = "공용" if top_folder == "공용" else top_folder
        if data["model"] != expected_model:
            errors.append(f"model 필드({data['model']!r})가 상위 폴더({expected_model!r})와 불일치")

    if isinstance(data.get("category"), str) and parent_folder and data["category"] != parent_folder:
        errors.append(f"category 필드({data['category']!r})가 상위 폴더({parent_folder!r})와 불일치")

    if parent_folder == "theme" and top_folder == "공용" and data.get("model") != "공용":
        errors.append("공용 theme인데 model이 '공용'이 아님")

    if isinstance(data.get("created"), str):
        created = data["created"]
        valid = bool(DATE_RE.match(created))
        if valid:
            try:
                datetime.date.fromisoformat(created)
            except ValueError:
                valid = False
        if not valid:
            errors.append(f"created가 실제 날짜(YYYY-MM-DD)가 아님: {created!r}")

    if parent_folder != "negative" and isinstance(data.get("positive"), str) and not data["positive"].strip():
        errors.append("positive가 비어 있음")

    if parent_folder == "negative" and isinstance(data.get("negative"), str) and not data["negative"].strip():
        errors.append("negative 카테고리인데 negative 필드가 비어 있음")

    tags = data.get("tags")
    if "tags" in data:
        if not isinstance(tags, list):
            errors.append(f"tags가 배열이 아님 ({_type_name(tags)})")
        else:
            for i, t in enumerate(tags):
                if not isinstance(t, str) or not t.strip():
                    errors.append(f"tags[{i}]가 비어 있지 않은 문자열이 아님 ({t!r})")
    tags = [t for t in tags if isinstance(t, str)] if isinstance(tags, list) else []

    if "settings" in data:
        settings = data["settings"]
        if not isinstance(settings, dict):
            errors.append(f"settings가 객체가 아님 ({_type_name(settings)})")
        else:
            for key, types in SETTINGS_TYPES.items():
                if key in settings and not _is_type(settings[key], types):
                    errors.append(f"settings.{key} 자료형 오류 ({settings[key]!r})")

    for key in TOP_STRING_LIST_FIELDS:
        if key in data and not _is_string_list(data[key]):
            errors.append(f"{key}가 문자열 배열이 아님 ({data[key]!r})")
    for key in TOP_BOOL_FIELDS:
        if key in data and not isinstance(data[key], bool):
            errors.append(f"{key}가 true/false가 아님 ({data[key]!r})")

    slot = data.get("slot")
    if "slot" in data:
        if not isinstance(slot, dict):
            errors.append(f"slot이 객체가 아님 ({_type_name(slot)})")
        else:
            _check_slot(slot, errors)

    if "management" in data:
        m = data["management"]
        if not isinstance(m, dict):
            errors.append(f"management가 객체가 아님 ({_type_name(m)})")
        else:
            _check_management(m, errors)

    looks_slot_related = any(t in ("slot", "social-casino") for t in tags) or "slot" in s("name").lower()
    if looks_slot_related and "slot" not in data:
        warnings.append("슬롯 관련으로 보이는데 slot 객체 없음")

    if isinstance(slot, dict):
        if slot.get("asset_role") == "symbol" and not slot.get("symbol_tier"):
            warnings.append("asset_role=symbol인데 symbol_tier 없음")
        if slot.get("symbol_tier") == "special" and not slot.get("special_type"):
            warnings.append("symbol_tier=special인데 special_type 없음")

    if parent_folder == "negative":
        notes = s("notes")
        if "미사용" not in notes and "연결" not in notes:
            warnings.append("negative notes에 워크플로우 연결 여부 기록 없음")

    if parent_folder == "sub_theme" and isinstance(slot, dict):
        requested = slot.get("suppress_parent_backdrop_phrases") or []
        family = slot.get("theme_family")
        # theme_family가 문자열이 아니면 _check_slot이 이미 자료형 오류를 기록했다.
        # []/{}는 해시 불가라 dict 조회 시 TypeError가 나므로 문자열일 때만 대조한다.
        if requested and _is_string_list(requested) and isinstance(family, str):
            allowed = (theme_index or {}).get(family, [])
            unmatched = [p for p in requested if p not in allowed]
            if unmatched:
                warnings.append(
                    f"suppress_parent_backdrop_phrases 중 부모 theme(backdrop_phrases)에 없는 항목: {unmatched}"
                )

    return errors, warnings


def validate(prompt_root):
    """(all_errors, all_warnings, parsed_count, schema_count). 오류/경고는 rel_path -> 목록."""
    theme_index = build_theme_backdrop_index(prompt_root)
    seen_names = {}
    seen_positives = {}
    all_errors = {}
    all_warnings = {}
    parsed_count = 0
    schema_count = 0

    for path, rel_path in iter_json_files(prompt_root):
        parsed_count += 1
        data, err = load_json(path)
        if err:
            all_errors[rel_path] = [err]
            continue
        if not is_schema_target(rel_path):
            continue

        schema_count += 1
        errors, warnings = check_data(data, rel_path, theme_index)

        if isinstance(data, dict):
            parts = rel_path.split("/")
            top_folder = parts[0]
            parent_folder = parts[-2] if len(parts) >= 2 else None

            name = data.get("name")
            if isinstance(name, str) and name:
                key = (top_folder, parent_folder, name)
                if key in seen_names:
                    errors.append(f"동일 name 중복: {seen_names[key]}")
                else:
                    seen_names[key] = rel_path

            positive = data.get("positive")
            if isinstance(positive, str) and positive:
                pkey = (top_folder, parent_folder, positive)
                if pkey in seen_positives:
                    warnings.append(f"동일 positive 중복: {seen_positives[pkey]}")
                else:
                    seen_positives[pkey] = rel_path

        if errors:
            all_errors[rel_path] = errors
        if warnings:
            all_warnings[rel_path] = warnings

    return all_errors, all_warnings, parsed_count, schema_count


def run(prompt_root):
    """검사 실행 후 종료 코드(0/1)를 돌려준다."""
    all_errors, all_warnings, parsed_count, schema_count = validate(prompt_root)

    print(f"JSON 파싱 검사 대상: {parsed_count}개 (관리/보관 폴더 포함)")
    print(f"프롬프트 스키마 검사 대상: {schema_count}개")
    print(f"FAIL: {len(all_errors)}개 파일 / WARNING: {len(all_warnings)}개 파일\n")

    failed = bool(all_errors)
    if parsed_count == 0 or schema_count == 0:
        print(f"[FAIL] 검사 대상이 0개 — 경로 확인 필요: {prompt_root}")
        failed = True

    for rel_path, errors in all_errors.items():
        print(f"[FAIL] {rel_path}")
        for e in errors:
            print(f"  - {e}")

    for rel_path, warnings in all_warnings.items():
        print(f"[WARN] {rel_path}")
        for w in warnings:
            print(f"  - {w}")

    if not failed:
        print("\n필수 검사 전부 PASS.")
    return 1 if failed else 0


def main():
    return run(PROMPT_ROOT)


if __name__ == "__main__":
    sys.exit(main())
