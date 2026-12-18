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


class _FakeImage:
    """torch.Tensor 없이 .shape만 흉내 내는 CI 전용 stub (BHWC 순서 가정)."""

    def __init__(self, shape):
        self.shape = shape


def main():
    gen = nodes.BbubbuPromptArchiveArtworkGenerator()

    # 1. 노드 등록
    check(
        "NODE_CLASS_MAPPINGS에 Artwork Generator/Lighting Builder 둘 다 등록",
        set(nodes.NODE_CLASS_MAPPINGS.keys())
        == {"bbubbuPromptArchiveArtworkGenerator", "bbubbuPromptArchiveLightingBuilder"},
    )

    # 2. 출력 구조 (기존 9개 + reference_image)
    check(
        "RETURN_TYPES/RETURN_NAMES 10개(기존 9개 + reference_image)",
        len(gen.RETURN_TYPES) == 10 and len(gen.RETURN_NAMES) == 10,
    )
    check("10번째 출력 이름이 reference_image", gen.RETURN_NAMES[9] == "reference_image")
    check("10번째 출력이 IMAGE 타입", gen.RETURN_TYPES[9] == "IMAGE")
    check(
        "기존 9개 출력 이름 순서 보존",
        gen.RETURN_NAMES[:9]
        == (
            "positive", "negative", "tags", "steps", "cfg",
            "sampler_name", "scheduler", "width", "height",
        ),
    )
    check("OUTPUT_TOOLTIPS 10개 등록", len(gen.OUTPUT_TOOLTIPS) == 10)

    # 3. subject 필수 입력 (기존 동작 보존)
    try:
        gen.load(subject="")
        check("subject 비어있으면 ValueError", False)
    except ValueError:
        check("subject 비어있으면 ValueError", True)

    # 4. IMAGE 패스스루 — Manual 모드 (해상도 계산 영향 없이 그대로 전달)
    sentinel = object()
    out = gen.load(subject="test subject", resolution_mode="Manual", image=sentinel,
                   canvas_width=777, canvas_height=555)
    check("Manual 모드에서 reference_image가 입력과 동일 객체", out[9] is sentinel)
    check("Manual 모드에서 canvas_width/height는 Manual 값 그대로", out[7] == 777 and out[8] == 555)

    # 5. IMAGE 패스스루 — Auto from Image (해상도 계산 + 패스스루 동시 확인)
    fake_img = _FakeImage((1, 300, 200, 3))  # height=300, width=200
    out = gen.load(subject="test subject", resolution_mode="Auto from Image", image=fake_img)
    check("Auto from Image 해상도 계산(width=200, height=300)", out[7] == 200 and out[8] == 300)
    check("Auto from Image에서도 reference_image가 입력과 동일 객체", out[9] is fake_img)

    # 6. IMAGE 미연결 시 안전 동작
    out = gen.load(subject="test subject", resolution_mode="Auto from Image", image=None,
                   canvas_width=1024, canvas_height=1024)
    check("image 미연결 + Auto from Image: 예외 없이 Manual 값 fallback", out[7] == 1024 and out[8] == 1024)
    check("image 미연결 시 reference_image는 None", out[9] is None)

    # 7. 오른쪽/왼쪽 시선 — 화면 기준 문구 + 머리/몸통 방향 불변 안전장치
    right_gaze = display_for("gaze_direction", "오른쪽_응시.json")
    out = gen.load(subject="a character", gaze_direction=right_gaze)
    check("오른쪽 응시: screen-right 문구 포함", "screen-right" in out[0])
    check("오른쪽 응시: 머리/몸통 방향 불변 안전장치 포함", "body pose unchanged" in out[0])

    left_gaze = display_for("gaze_direction", "왼쪽_응시.json")
    out = gen.load(subject="a character", gaze_direction=left_gaze)
    check("왼쪽 응시: screen-left 문구 포함", "screen-left" in out[0])

    # 8. gaze_direction 선택 시 asset_type 기본 eye-contact 문구 충돌 제거
    character_asset = display_for("asset_type", "캐릭터.json")
    out = gen.load(subject="a character", asset_type=character_asset, gaze_direction=right_gaze)
    check(
        "gaze_direction 선택 시 asset_type 기본 eye-contact 문구 제거됨",
        "making direct eye contact with the viewer" not in out[0],
    )

    # 9. 완전 후면(Back View) + 카메라 응시 모순 처리 회귀 (레거시 로직, 변경 없음 재확인)
    back_view = display_for("camera_angle", "완전_후면.json")
    direct_gaze = display_for("gaze_direction", "카메라_응시.json")
    out = gen.load(subject="a character", asset_type=character_asset,
                   camera_angle=back_view, gaze_direction=direct_gaze)
    check(
        "완전 후면 + 카메라 응시: eye-contact 문구가 최종 positive에 남지 않음",
        "making direct eye contact with the viewer" not in out[0]
        and "direct eye contact" not in out[0].lower(),
    )

    print(f"\n=== 총 {TOTAL}건 중 실패 {len(FAILURES)}건 ===")
    sys.exit(1 if FAILURES else 0)


if __name__ == "__main__":
    main()
