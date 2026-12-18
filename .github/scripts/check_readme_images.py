"""README.md가 참조하는 로컬 이미지 파일이 실제로 존재하는지 확인하는 검사.

다음 형식의 이미지 참조를 모두 찾는다:
  - HTML: <img src="examples/a.webp">, <img src='examples/a.webp'>
  - Markdown: ![alt](examples/a.webp), ![alt](<examples/a b.webp> "title")
경로 앞의 "./"는 무시하고(./examples/a.webp == examples/a.webp), URL 인코딩(%20 등)은
풀어서 저장소 루트 기준으로 확인한다. http(s)://, data:, // 로 시작하는 외부 참조는 건너뛴다.
로컬 이미지 참조가 0개면 정규식/README 구조가 바뀌어 아무것도 검사하지 못한 것으로 보고 실패한다.

파일을 생성/수정하지 않는 순수 읽기 전용 검사이며 표준 라이브러리만 쓴다.
"""
import os
import re
import sys
import urllib.parse

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
REPO_ROOT = os.path.realpath(os.path.join(SCRIPT_DIR, "..", ".."))
README_PATH = os.path.join(REPO_ROOT, "README.md")

HTML_SRC_RE = re.compile(r"""<img\b[^>]*?\bsrc\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.IGNORECASE)
MD_IMAGE_RE = re.compile(r"""!\[[^\]]*\]\(\s*(?:<([^>]*)>|([^)\s]+))(?:\s+["'][^)]*["'])?\s*\)""")
EXTERNAL_PREFIXES = ("http://", "https://", "data:", "//", "mailto:")


def find_local_refs(text):
    refs = []
    for m in HTML_SRC_RE.finditer(text):
        refs.append(m.group(1) if m.group(1) is not None else m.group(2))
    for m in MD_IMAGE_RE.finditer(text):
        refs.append(m.group(1) if m.group(1) is not None else m.group(2))
    return [r.strip() for r in refs if r.strip() and not r.strip().lower().startswith(EXTERNAL_PREFIXES)]


def _normalize(ref):
    path = urllib.parse.unquote(ref.split("#", 1)[0].split("?", 1)[0])
    while path.startswith("./"):
        path = path[2:]
    return path


def find_missing(refs, repo_root):
    missing = []
    root = os.path.realpath(repo_root)
    for ref in refs:
        rel = _normalize(ref)
        full = os.path.realpath(os.path.join(root, *rel.split("/")))
        try:
            inside = os.path.commonpath([root, full]) == root
        except ValueError:  # Windows에서 드라이브가 다른 경로
            inside = False
        if not rel or rel.startswith("/") or not inside or not os.path.isfile(full):
            missing.append(ref)
    return missing


def run(readme_path, repo_root):
    if not os.path.isfile(readme_path):
        print(f"[FAIL] README.md를 찾을 수 없음: {readme_path}")
        return 1

    with open(readme_path, "r", encoding="utf-8") as f:
        text = f.read()

    refs = find_local_refs(text)
    print(f"README.md 안 로컬 이미지 참조: {len(refs)}개")
    if not refs:
        print("[FAIL] 로컬 이미지 참조가 0개 — README 구조나 검사 패턴이 바뀌었는지 확인 필요")
        return 1

    missing = find_missing(refs, repo_root)
    if missing:
        print(f"[FAIL] 존재하지 않는 이미지 참조 {len(missing)}개")
        for ref in missing:
            print(f"  - {ref}")
        return 1

    print("README 이미지 참조 전부 PASS.")
    return 0


def main():
    return run(README_PATH, REPO_ROOT)


if __name__ == "__main__":
    sys.exit(main())
