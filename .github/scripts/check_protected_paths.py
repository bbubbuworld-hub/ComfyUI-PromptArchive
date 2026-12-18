"""PR이 보호 대상 경로를 건드리는지 감지해서 명확히 보고하는 검사.

CLAUDE.md의 핵심 금지사항과 이번 CI 구축 작업의 "절대 변경 금지" 목록(Style v10 등 기존
Style, Artwork Generator 기존 기능, Lighting Builder, Camera/Gaze Direction 프롬프트,
Body Type, IMAGE 패스스루, nodes.py)에 대응하는 경로 목록이다. 이 목록은 사람이 보고
바로 고칠 수 있는 평범한 파이썬 리스트일 뿐이며, 통과시키려면 반드시 수정해야 하는
하드코딩된 영구 차단 장치가 아니다 — 이 검사는 "보호 대상이 바뀌었으니 리뷰어가 의도적인
변경인지 눈으로 확인하라"는 신호를 CI 실패로 명확히 드러내는 용도다. 이 저장소는 아직
브랜치 보호 규칙(필수 상태 검사)을 설정하지 않았으므로, 이 검사가 실패해도 기술적으로
병합을 막지는 않는다 — 사람의 최종 승인 절차에 신호를 더하는 역할만 한다.

PR 이벤트에서만 의미가 있으므로(비교 기준 브랜치가 필요), pull_request 트리거에서만
실행하도록 워크플로우 쪽에서 조건을 건다. BASE_SHA/HEAD_SHA 환경변수가 없으면 비교를
건너뛰고 PASS 처리한다(의도적으로 건너뛴 것임을 출력에 명시).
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


def changed_files(base_sha, head_sha):
    result = subprocess.run(
        ["git", "diff", "--name-only", f"{base_sha}...{head_sha}"],
        capture_output=True, text=True, check=True,
    )
    return [line for line in result.stdout.splitlines() if line]


def main():
    base_sha = os.environ.get("BASE_SHA")
    head_sha = os.environ.get("HEAD_SHA")

    if not base_sha or not head_sha:
        print("BASE_SHA/HEAD_SHA가 없어 보호 대상 경로 비교를 건너뜀 (PR 이벤트 전용 검사).")
        sys.exit(0)

    files = changed_files(base_sha, head_sha)
    print(f"이 PR에서 변경된 파일: {len(files)}개")

    hits = []
    for f in files:
        for protected in PROTECTED_PATHS:
            if f == protected or f.startswith(protected):
                hits.append((f, protected))
                break

    if hits:
        print(f"\n[FAIL] 보호 대상 경로 변경 감지 {len(hits)}건 — 의도된 변경인지 리뷰어 확인 필요:")
        for f, protected in hits:
            print(f"  - {f}  (보호 대상: {protected})")
        sys.exit(1)

    print("보호 대상 경로 변경 없음. PASS.")
    sys.exit(0)


if __name__ == "__main__":
    main()
