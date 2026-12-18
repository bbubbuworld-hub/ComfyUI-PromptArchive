"""PR이 보호 대상 경로를 건드리는지 감지해서 명확히 보고하는 검사.

CLAUDE.md의 핵심 금지사항과 이번 CI 구축 작업의 "절대 변경 금지" 목록(Style v10 등 기존
Style, Artwork Generator 기존 기능, Lighting Builder, Camera/Gaze Direction 프롬프트,
Body Type, IMAGE 패스스루, nodes.py)에 대응하는 경로 목록이다. 이 목록은 사람이 보고
바로 고칠 수 있는 평범한 파이썬 리스트일 뿐이며, 통과시키려면 반드시 수정해야 하는
하드코딩된 영구 차단 장치가 아니다 — 이 검사는 "보호 대상이 바뀌었으니 리뷰어가 의도적인
변경인지 눈으로 확인하라"는 신호를 CI 실패로 명확히 드러내는 용도다. 이 저장소는 아직
브랜치 보호 규칙(필수 상태 검사)을 설정하지 않았으므로, 이 검사가 실패해도 기술적으로
병합을 막지는 않는다 — 사람의 최종 승인 절차에 신호를 더하는 역할만 한다.

변경 파일 목록은 `git diff --name-status -z --no-renames`로 얻고 UTF-8로 명시 디코딩한다.
-z가 없으면 Git이 한글 경로를 "prompts/\\352\\263\\265..."처럼 인용·이스케이프해서
접두사 비교가 전부 빗나간다(실제로 좌우 응시 JSON 변경이 PASS로 통과했던 원인).
--no-renames로 이름 변경을 삭제(D)+추가(A)로 분리하므로 보호 경로에서 밖으로 옮긴 경우도
원래 경로 쪽 삭제로 감지된다.

BASE_SHA/HEAD_SHA가 없을 때: pull_request 이벤트(GITHUB_EVENT_NAME=pull_request)에서는
비교 자체를 못 한 것이므로 FAIL, 그 외(로컬 수동 실행 등)에서는 건너뛰고 PASS 처리한다.
"""
import os
import subprocess
import sys

PROTECTED_PATHS = [
    "prompts/공용/style/",
    "prompts/공용/camera/",
    "prompts/공용/camera_angle/",
    "prompts/공용/shot_distance/",
    "prompts/공용/gaze_direction/",
    "prompts/공용/body_type/",
    "prompts/공용/lighting_type/",
    "prompts/공용/lighting_color/",
    "prompts/공용/lighting_secondary/",
    "prompts/공용/lighting_direction/",
    "prompts/공용/lighting_intensity/",
    "prompts/공용/lighting_reflection/",
    "prompts/공용/lighting_bloom/",
    "nodes.py",
]


def changed_files(base_sha, head_sha, cwd=None):
    """(상태 문자, 경로) 목록. 상태는 A/M/D/T 등 (--no-renames라 R/C는 나오지 않음)."""
    result = subprocess.run(
        ["git", "diff", "--name-status", "-z", "--no-renames", f"{base_sha}...{head_sha}"],
        capture_output=True, check=True, cwd=cwd,
    )
    fields = result.stdout.decode("utf-8").split("\0")
    if fields and fields[-1] == "":
        fields.pop()
    return [(fields[i], fields[i + 1]) for i in range(0, len(fields), 2)]


def find_hits(changes, protected_paths=PROTECTED_PATHS):
    hits = []
    for status, path in changes:
        for protected in protected_paths:
            if path == protected or (protected.endswith("/") and path.startswith(protected)):
                hits.append((status, path, protected))
                break
    return hits


def main():
    base_sha = os.environ.get("BASE_SHA")
    head_sha = os.environ.get("HEAD_SHA")

    if not base_sha or not head_sha:
        if os.environ.get("GITHUB_EVENT_NAME") == "pull_request":
            print("[FAIL] pull_request 이벤트인데 BASE_SHA/HEAD_SHA가 비어 있어 보호 대상 경로를 비교할 수 없음.")
            return 1
        print("BASE_SHA/HEAD_SHA가 없어 보호 대상 경로 비교를 건너뜀 (PR 이벤트 전용 검사).")
        return 0

    try:
        changes = changed_files(base_sha, head_sha)
    except subprocess.CalledProcessError as e:
        print(f"[FAIL] git diff 실행 실패 ({base_sha}...{head_sha}): "
              f"{e.stderr.decode('utf-8', 'replace').strip()}")
        return 1

    print(f"이 PR에서 변경된 파일: {len(changes)}개")

    hits = find_hits(changes)
    if hits:
        print(f"\n[FAIL] 보호 대상 경로 변경 감지 {len(hits)}건 — 의도된 변경인지 리뷰어 확인 필요:")
        for status, path, protected in hits:
            print(f"  - [{status}] {path}  (보호 대상: {protected})")
        return 1

    print("보호 대상 경로 변경 없음. PASS.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
