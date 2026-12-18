"""nodes.py 기능 회귀 검사 (CI 전용, 외부 의존성 없음).

이 스크립트는 실제 PyTorch 텐서 대신 ".shape" 속성만 흉내 낸 순수 Python stub
(`_FakeImage`)으로 IMAGE 패스스루/Auto-from-Image 계산을 검증한다. nodes.py의
load()는 image.shape[1]/[2]만 읽고 텐서 연산은 전혀 하지 않으므로 이것으로 충분하다 —
실제 torch.Tensor를 쓰는 더 엄격한 텐서 동일성 검증은 로컬 전용 테스트에서만 수행하고,
CI에는 무거운 PyTorch 의존성을 추가하지 않는다.

드롭다운 표시 문자열(예: "오른쪽 응시 (...) [공용]")은 하드코딩하지 않고, nodes.py 자신의
_display_name_map()으로 매번 동적으로 찾는다 — name 필드가 나중에 바뀌어도(예: Display Name
정책에 따른 표기 변경) 이 테스트가 깨지지 않도록 하기 위함이다.
"""
import importlib.util
import json
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
REPO_ROOT = os.path.realpath(os.path.join(SCRIPT_DIR, "..", ".."))
FAKE_COMFY_DIR = os.path.join(SCRIPT_DIR, "fake_comfy")

sys.path.insert(0, FAKE_COMFY_DIR)

_spec = importlib.util.spec_from_file_location("nodes", os.path.join(REPO_ROOT, "nodes.py"))
nodes = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nodes)

FAILURES = []
TOTAL = 0


def check(label, condition):
    global TOTAL
    TOTAL += 1
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {label}")
    if not condition:
        FAILURES.append(label)


def display_for(subpath, suffix):
    """subpath 카테고리 안에서 rel_path가 suffix로 끝나는 항목의 드롭다운 표시 문자열을 찾는다."""
    mapping = nodes._display_name_map(subpath)
    for display, rel_path in mapping.items():
        if rel_path.endswith(suffix):
            return display
    raise AssertionError(f"{subpath}에서 '{suffix}'로 끝나는 파일을 찾을 수 없음")


def read_prompt(subpath, suffix):
    """드롭다운 매핑을 거치지 않고 JSON 파일을 직접 읽어 기대값 계산에 쓴다."""
    rel_path = nodes._display_name_map(subpath)[display_for(subpath, suffix)]
    with open(os.path.join(nodes.PROMPT_ROOT, *rel_path.split("/")), "r", encoding="utf-8") as f:
        return json.load(f)


def ordered_unique(items):
    out = []
    for item in items:
        if item not in out:
            out.append(item)
    return out


class _FakeImage:
    """torch.Tensor 없이 .shape만 흉내 내는 CI 전용 stub (BHWC 순서 가정)."""

    def __init__(self, shape):
        self.shape = shape




EYE_CONTACT = "making direct eye contact with the viewer"
BODY_POSE_GUARD = "head orientation and body pose unchanged"


def test_registration():
    check(
        "NODE_CLASS_MAPPINGS 키가 Artwork Generator/Lighting Builder 두 개뿐",
        set(nodes.NODE_CLASS_MAPPINGS.keys())
        == {"bbubbuPromptArchiveArtworkGenerator", "bbubbuPromptArchiveLightingBuilder"},
    )
    check(
        "Artwork Generator 키가 올바른 클래스에 연결",
        nodes.NODE_CLASS_MAPPINGS.get("bbubbuPromptArchiveArtworkGenerator")
        is nodes.BbubbuPromptArchiveArtworkGenerator,
    )
    check(
        "Lighting Builder 키가 올바른 클래스에 연결",
        nodes.NODE_CLASS_MAPPINGS.get("bbubbuPromptArchiveLightingBuilder")
        is nodes.BbubbuPromptArchiveLightingBuilder,
    )
    check(
        "NODE_DISPLAY_NAME_MAPPINGS 키가 NODE_CLASS_MAPPINGS와 동일",
        set(nodes.NODE_DISPLAY_NAME_MAPPINGS) == set(nodes.NODE_CLASS_MAPPINGS),
    )


def test_artwork_outputs(gen):
    samplers = nodes.comfy.samplers.KSampler.SAMPLERS
    schedulers = nodes.comfy.samplers.KSampler.SCHEDULERS
    expected_types = (
        "STRING", "STRING", "STRING", "INT", "FLOAT",
        samplers, schedulers, "INT", "INT", "IMAGE",
    )
    expected_names = (
        "positive", "negative", "tags", "steps", "cfg",
        "sampler_name", "scheduler", "width", "height", "reference_image",
    )
    check("RETURN_TYPES 10개 순서·타입 일치(width/height INT, reference_image IMAGE)",
          tuple(gen.RETURN_TYPES) == expected_types)
    check("sampler_name/scheduler 출력 타입이 comfy.samplers 콤보 목록 그대로",
          gen.RETURN_TYPES[5] is samplers and gen.RETURN_TYPES[6] is schedulers)
    check("RETURN_NAMES 10개 순서 일치", tuple(gen.RETURN_NAMES) == expected_names)
    check("OUTPUT_TOOLTIPS 10개 등록", len(gen.OUTPUT_TOOLTIPS) == 10)

    out = gen.load(subject="test subject")
    check("load() 반환 길이 10", isinstance(out, tuple) and len(out) == 10)
    check("load() positive/negative/tags가 str",
          all(isinstance(v, str) for v in out[0:3]))
    check("load() steps가 int(bool 아님)",
          isinstance(out[3], int) and not isinstance(out[3], bool))
    check("load() cfg가 float", isinstance(out[4], float))
    check("load() sampler_name/scheduler가 콤보 목록 안의 str",
          isinstance(out[5], str) and out[5] in samplers
          and isinstance(out[6], str) and out[6] in schedulers)
    check("load() width/height가 int",
          all(isinstance(v, int) and not isinstance(v, bool) for v in out[7:9]))
    check("load() 기본값: positive가 subject로 시작, width/height 1024, reference_image None",
          out[0].startswith("test subject") and out[7] == 1024 and out[8] == 1024 and out[9] is None)

    try:
        gen.load(subject="")
        check("subject 비어있으면 ValueError", False)
    except ValueError:
        check("subject 비어있으면 ValueError", True)


def test_image_passthrough(gen):
    sentinel = object()
    out = gen.load(subject="test subject", resolution_mode="Manual", image=sentinel,
                   canvas_width=777, canvas_height=555)
    check("Manual 모드에서 reference_image가 입력과 동일 객체", out[9] is sentinel)
    check("Manual 모드에서 canvas_width/height는 Manual 값 그대로", out[7] == 777 and out[8] == 555)

    fake_img = _FakeImage((1, 300, 200, 3))  # height=300, width=200
    out = gen.load(subject="test subject", resolution_mode="Auto from Image", image=fake_img)
    check("Auto from Image 해상도 계산(width=200, height=300)", out[7] == 200 and out[8] == 300)
    check("Auto from Image 결과 width/height가 int",
          isinstance(out[7], int) and isinstance(out[8], int))
    check("Auto from Image에서도 reference_image가 입력과 동일 객체", out[9] is fake_img)

    out = gen.load(subject="test subject", resolution_mode="Auto from Image", image=None,
                   canvas_width=1024, canvas_height=1024)
    check("image 미연결 + Auto from Image: 예외 없이 Manual 값 fallback", out[7] == 1024 and out[8] == 1024)
    check("image 미연결 시 reference_image는 None", out[9] is None)


def test_lighting_builder():
    cls = nodes.NODE_CLASS_MAPPINGS["bbubbuPromptArchiveLightingBuilder"]
    builder = cls()
    check("Lighting Builder RETURN_TYPES == (STRING, STRING)",
          tuple(cls.RETURN_TYPES) == ("STRING", "STRING"))
    check("Lighting Builder RETURN_NAMES == (positive, tags)",
          tuple(cls.RETURN_NAMES) == ("positive", "tags"))
    check("Lighting Builder FUNCTION == load", cls.FUNCTION == "load")

    optional = cls.INPUT_TYPES()["optional"]
    expected_keys = {
        "light_type", "primary_color", "secondary_light", "secondary_color",
        "direction", "intensity", "reflection", "bloom", "custom_lighting",
    }
    check("Lighting Builder 입력 키 9개(조명 8 + custom_lighting)", set(optional) == expected_keys)
    check("primary_color/secondary_color가 같은 lighting_color 목록 공유",
          optional["primary_color"][0] == optional["secondary_color"][0]
          and len(optional["primary_color"][0]) > 1)
    check("조명 드롭다운 첫 항목이 '선택 안 함'",
          all(optional[k][0][0] == nodes.NONE_OPTION for k in expected_keys - {"custom_lighting"}))

    out = builder.load()
    check("Lighting Builder 기본 호출: ('', '') 2개 반환", out == ("", ""))

    out = builder.load(light_type=nodes.NONE_OPTION, primary_color=nodes.NONE_OPTION)
    check("Lighting Builder '선택 안 함'만 선택: ('', '')", out == ("", ""))

    rim = read_prompt("lighting_type", "림_라이트.json")
    gold = read_prompt("lighting_color", "골든_옐로우.json")
    blue = read_prompt("lighting_color", "딥_블루.json")
    out = builder.load(
        light_type=display_for("lighting_type", "림_라이트.json"),
        primary_color=display_for("lighting_color", "골든_옐로우.json"),
        secondary_color=display_for("lighting_color", "딥_블루.json"),
        custom_lighting="  soft custom glow  ",
    )
    check("Lighting Builder 대표 조명 호출: 2개 반환, 둘 다 str",
          isinstance(out, tuple) and len(out) == 2 and all(isinstance(v, str) for v in out))
    check(
        "Lighting Builder 병합 순서: light_type, primary_color, secondary_color, custom_lighting(strip)",
        out[0] == ", ".join([rim["positive"], gold["positive"], blue["positive"], "soft custom glow"]),
    )
    check(
        "Lighting Builder 태그: 선택 순서대로 중복 제거 병합",
        out[1] == ", ".join(ordered_unique(rim["tags"] + gold["tags"] + blue["tags"])),
    )

    out = builder.load(custom_lighting="only custom light")
    check("Lighting Builder 사용자 조명만: positive=사용자 문구, tags 빈 문자열",
          out == ("only custom light", ""))


def test_gaze(gen):
    right = read_prompt("gaze_direction", "오른쪽_응시.json")
    left = read_prompt("gaze_direction", "왼쪽_응시.json")
    camera_gaze = read_prompt("gaze_direction", "카메라_응시.json")
    back_view = read_prompt("camera_angle", "완전_후면.json")
    character = read_prompt("asset_type", "캐릭터.json")

    right_disp = display_for("gaze_direction", "오른쪽_응시.json")
    left_disp = display_for("gaze_direction", "왼쪽_응시.json")
    character_disp = display_for("asset_type", "캐릭터.json")

    out = gen.load(subject="a character", gaze_direction=right_disp)[0]
    check("오른쪽 응시: 선택한 프롬프트 전체가 positive에 병합", right["positive"] in out)
    check("오른쪽 응시: screen-right 포함, screen-left 없음",
          "screen-right" in out and "screen-left" not in out)
    check("오른쪽 응시: 머리/몸통 방향 불변 안전장치 포함", BODY_POSE_GUARD in out)

    out = gen.load(subject="a character", gaze_direction=left_disp)[0]
    check("왼쪽 응시: 선택한 프롬프트 전체가 positive에 병합", left["positive"] in out)
    check("왼쪽 응시: screen-left 포함, screen-right 없음",
          "screen-left" in out and "screen-right" not in out)
    check("왼쪽 응시: 머리/몸통 방향 불변 안전장치 포함", BODY_POSE_GUARD in out)

    # 대조군: gaze_direction 미선택이면 캐릭터 기본 eye-contact 문구가 그대로 남아야 한다.
    check("대조군 전제: 캐릭터 asset_type에 기본 eye-contact 문구 존재",
          EYE_CONTACT in character["positive"] and EYE_CONTACT in character.get("gaze_phrases", []))
    out = gen.load(subject="a character", asset_type=character_disp)[0]
    check("대조군: gaze_direction 미선택 시 캐릭터 기본 eye-contact 문구 유지", EYE_CONTACT in out)

    out = gen.load(subject="a character", asset_type=character_disp, gaze_direction=right_disp)[0]
    check("캐릭터+오른쪽 응시: 기본 eye-contact 문구 제거", EYE_CONTACT not in out)
    check("캐릭터+오른쪽 응시: 오른쪽 응시 프롬프트는 병합됨", right["positive"] in out)
    check("캐릭터+오른쪽 응시: 캐릭터 나머지 문구는 유지",
          "slot game character" in out and "mascot design" in out)

    out = gen.load(subject="a character", asset_type=character_disp,
                   camera_angle=display_for("camera_angle", "완전_후면.json"),
                   gaze_direction=display_for("gaze_direction", "카메라_응시.json"))[0]
    check("완전 후면 + 카메라 응시: 후면 프롬프트는 병합됨", back_view["positive"] in out)
    check("완전 후면 + 카메라 응시: 카메라 응시 프롬프트 제외", camera_gaze["positive"] not in out)
    check("완전 후면 + 카메라 응시: eye-contact 문구 없음",
          EYE_CONTACT not in out and "direct eye contact" not in out.lower())


def main():
    gen = nodes.BbubbuPromptArchiveArtworkGenerator()
    test_registration()
    test_artwork_outputs(gen)
    test_image_passthrough(gen)
    test_lighting_builder()
    test_gaze(gen)

    print(f"\n=== 총 {TOTAL}건 중 실패 {len(FAILURES)}건 ===")
    sys.exit(1 if FAILURES else 0)


if __name__ == "__main__":
    main()
