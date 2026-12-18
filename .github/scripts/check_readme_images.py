"""README.md가 참조하는 examples/ 이미지 파일이 실제로 존재하는지 확인하는 검사.

README.md 안의 src="examples/..." 패턴을 모두 찾아 저장소에 해당 파일이 있는지
확인한다. 파일을 생성/수정하지 않는 순수 읽기 전용 검사이며 표준 라이브러리만 쓴다.
"""
import os
import re
import sys

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
REPO_ROOT = os.path.realpath(os.path.join(SCRIPT_DIR, "..", ".."))
README_PATH = os.path.join(REPO_ROOT, "README.md")

SRC_RE = re.compile(r'src="(examples/[^"]+)"')


def main():
    if not os.path.isfile(README_PATH):
        print("[FAIL] README.md를 찾을 수 없음")
        sys.exit(1)

    with open(README_PATH, "r", encoding="utf-8") as f:
        text = f.read()

    refs = SRC_RE.findall(text)
    print(f"README.md 안 examples/ 이미지 참조: {len(refs)}개")

    missing = []
    for rel in refs:
        full_path = os.path.join(REPO_ROOT, *rel.split("/"))
        if not os.path.isfile(full_path):
            missing.append(rel)

    if missing:
        print(f"[FAIL] 존재하지 않는 이미지 참조 {len(missing)}개")
        for rel in missing:
            print(f"  - {rel}")
        sys.exit(1)

    print("README 이미지 참조 전부 PASS.")
    sys.exit(0)


if __name__ == "__main__":
    main()
