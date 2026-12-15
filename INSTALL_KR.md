# ComfyUI-PromptArchive 설치 가이드

## 이 프로그램은 무엇인가요?

**PromptArchive**는 ComfyUI에서 쓰는 커스텀 노드입니다. 미리 정리해 둔 프롬프트
`.json` 파일들을 테마·화풍·카메라 등 카테고리별로 조립해서, 이미지 생성에 바로 쓸
수 있는 `positive`/`negative` 프롬프트를 자동으로 만들어 줍니다. 직접 프롬프트
문장을 한 줄 한 줄 타이핑하지 않아도, 드롭다운에서 원하는 항목을 고르기만 하면
됩니다.

이 패키지는 노드 2개를 제공합니다.

- **Artwork Generator**: 캐릭터·슬롯 심볼 등 아트워크용 프롬프트를 만드는 메인
  노드입니다. 테마, 체형(Body Type), 재질, 구도, 화풍, 카메라 등을 선택하면 전부
  합쳐진 프롬프트를 얻을 수 있습니다.
- **Lighting Builder**: 조명(라이팅) 묘사만 따로 모아 만들어주는 보조 노드입니다.

> 설치 전에 아래 "사용 시 주의사항"을 꼭 읽어 주세요.

---

## 신규 설치 방법

ComfyUI를 처음 쓰는 분도 따라 할 수 있도록 단계별로 안내합니다. 아래 두 방법 중 편한
쪽을 고르면 됩니다 — 설치가 끝나면 두 방법 모두 똑같이 동작합니다.

### 방법 1: GitHub에서 ZIP 다운로드

1. GitHub 저장소 페이지에서 **Code → Download ZIP**을 클릭해 다운로드합니다.
2. ZIP 파일의 압축을 해제합니다. (마우스 오른쪽 클릭 → "압축 풀기" 등)
3. 압축을 풀면 보통 `ComfyUI-PromptArchive-main`처럼 이름 뒤에 브랜치명이 붙은 폴더가
   생깁니다. `ComfyUI-PromptArchive`로 이름을 바꿔도 되고 그대로 둬도 동작에는 지장이
   없습니다.

### 방법 2: Git Clone

```
cd ComfyUI/custom_nodes
git clone https://github.com/bbubbuworld-hub/ComfyUI-PromptArchive.git
```

### 설치 마무리 (두 방법 공통)

1. (방법 1을 썼다면) 압축 해제한 `ComfyUI-PromptArchive` 폴더를 자신의 ComfyUI 설치
   경로 안 `ComfyUI/custom_nodes/` 폴더 바로 아래로 복사합니다. (방법 2로 Git Clone을
   했다면 이미 그 자리에 생성되어 있으므로 이 단계는 필요 없습니다.)
   - 예: `C:\ComfyUI\custom_nodes\ComfyUI-PromptArchive`
2. **폴더가 이중으로 겹치지 않았는지 확인합니다.** 즉 아래처럼 `nodes.py`가
   `custom_nodes` 바로 다음 한 단계 폴더 안에 있어야 정상입니다.
   ```
   ComfyUI/custom_nodes/ComfyUI-PromptArchive/nodes.py   (O, 정상)
   ComfyUI/custom_nodes/ComfyUI-PromptArchive/ComfyUI-PromptArchive/nodes.py   (X, 잘못됨)
   ```
3. ComfyUI를 **완전히 종료**한 뒤 다시 실행합니다. (단순 새로고침이 아니라 프로그램
   자체를 껐다가 켜야 합니다.)
4. ComfyUI 화면에서 노드를 추가할 때 "Artwork Generator"와 "Lighting Builder"를
   검색해 봅니다. 두 노드가 목록에 나타나면 설치가 정상적으로 된 것입니다.

---

## 기존 버전 업데이트 방법

이미 PromptArchive를 설치해서 쓰고 있었다면, 아래 순서로 업데이트합니다.

1. ComfyUI를 **완전히 종료**합니다.
2. 기존에 쓰던 `ComfyUI-PromptArchive` 폴더를 `custom_nodes` **바깥**(예: 바탕화면이나
   별도 백업 폴더)으로 옮기거나 복사해서 백업해 둡니다. 삭제하지 말고 백업만
   해두세요.
3. 새로 받은 `ComfyUI-PromptArchive` 폴더(GitHub ZIP 다운로드 또는 Git Clone, 둘 중
   어느 방법으로 받았든 상관없습니다)를 `custom_nodes` 안에 넣습니다
   (위 "신규 설치 방법 → 설치 마무리" 절차와 동일).
4. **`custom_nodes` 폴더 안에 구버전과 신버전 `ComfyUI-PromptArchive` 폴더가 동시에
   있으면 안 됩니다.** 반드시 하나만 남겨야 합니다.
5. ComfyUI를 재시작하고, 이전에 저장해 둔 워크플로우(.json)를 불러와 정상적으로
   열리는지 확인합니다.
6. 만약 업데이트 후 문제가 생기면, 2번에서 백업해 둔 기존 폴더를 다시
   `custom_nodes` 안에 넣고 ComfyUI를 재시작하면 업데이트 이전 상태로 되돌릴 수
   있습니다.

---

## 자주 발생하는 오류와 해결 방법

**노드가 검색되지 않을 때**
- `ComfyUI-PromptArchive` 폴더가 정확히 `ComfyUI/custom_nodes/` 바로 아래에 있는지
  다시 확인하세요.
- ComfyUI를 재시작했는지 확인하세요(설치 후에는 반드시 완전히 껐다 켜야 합니다).
- ComfyUI를 실행한 콘솔/터미널 창에 빨간색 오류 메시지가 있는지 확인하세요.

**폴더가 이중으로 중첩됐을 때**
- 위 "신규 설치 방법 → 설치 마무리"의 그림처럼 `nodes.py`가 몇 단계 깊이에 있는지 확인하세요.
- 중첩되어 있다면 안쪽 `ComfyUI-PromptArchive` 폴더를 한 단계 바깥으로 꺼내
  `custom_nodes` 바로 아래에 다시 위치시키세요.

**기존 버전과 충돌할 때**
- `custom_nodes` 폴더 안에 `ComfyUI-PromptArchive` 폴더가 두 개 이상 보이거나,
  이름만 다르게 지은 예전 버전 폴더가 남아 있지 않은지 확인하세요.
- "기존 버전 업데이트 방법"대로 구버전을 완전히 빼낸 뒤 신버전만 남기세요.

**재시작했는데 변경사항이 보이지 않을 때**
- 브라우저 새로고침만으로는 부족합니다. ComfyUI 프로그램(서버) 자체를 완전히
  종료했다가 다시 실행해야 합니다.
- 브라우저 쪽 캐시 문제일 수도 있으니, 브라우저에서 강력 새로고침
  (`Ctrl+F5` 또는 `Ctrl+Shift+R`)도 시도해 보세요.

---

## 사용 시 주의사항

- 공식 소스 코드 및 기본 제공 프롬프트(JSON)의 무단 수정을 금지합니다.
- 수정본 또는 원본 파일의 무단 재배포를 금지합니다.
- 저작권 및 전체 이용 조건은 저장소 최상위의 [`LICENSE`](LICENSE) 파일을 따릅니다.
- 이 프로그램으로 생성한 이미지의 이용은 실제로 사용한 이미지 생성 모델·API 서비스의
  약관과 관련 법률을 따릅니다.
