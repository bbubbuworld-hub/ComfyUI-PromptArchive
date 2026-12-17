# Prompt Archive 노드 사용 가이드 (초보자용)

> 이 파일은 `ComfyUI-PromptArchive` 저장소에 포함된 **공식 배포 문서**입니다. 이 저장소를
> clone하거나 ZIP으로 내려받으면 이 문서도 함께 포함됩니다.

## 1. PromptArchive 소개

**PromptArchive**는 미리 저장해둔 프롬프트를 드롭다운에서 골라 자동으로 조합해주는 ComfyUI 커스텀 노드다.

- 긴 영어 프롬프트를 직접 타이핑하지 않아도 된다 — 목록에서 클릭만 하면 된다.
- 노드는 **2개**뿐이다.
  - **bbubbu Prompt Archive - Artwork Generator**: `subject`(만들고 싶은 대상, 자유 입력 텍스트)를
    중심으로 테마·에셋 유형·재질·화풍·조명·카메라·품질 등을 골라 조합하는 메인 노드.
  - **bbubbu Prompt Archive - Lighting Builder**: 라이팅 프롬프트 조각만 전문으로 조합하는 독립 보조 노드.
- `subject`에 원하는 대상을 직접 문장으로 적는 방식이다.
- 더 자세한 노드 구조·병합 규칙·폴더 구조는 [README.md](../README.md)를 참고.

## 2. 준비물

- ComfyUI 실행(포터블 배포판이면 `run_nvidia_gpu.bat`/`run_cpu.bat` 등 해당 실행 스크립트, 수동
  설치라면 `python main.py` — 설치 방식에 맞는 방법으로 실행)
- 브라우저에서 `http://127.0.0.1:8188` 접속
- **이미지를 실제로 생성할 모델**: PromptArchive는 프롬프트 텍스트를 조합해주는 노드일 뿐,
  이미지 생성 모델 자체는 포함하지 않는다. 체크포인트 기반 로컬 모델(Qwen-Image, Flux2-Klein 등)
  이든 GPT Image·Seedream·Nano-Banana 같은 API 기반 생성 노드든, PromptArchive와는 별도로
  준비되어 있어야 한다. API 기반 노드는 ComfyUI에 별도 설치가 필요하고, 해당 서비스의 계정·
  접근 권한이 있어야 하며 크레딧이나 별도 과금이 발생할 수 있다. 모델마다 prompt를 받는 입력
  방식이 다르므로 사용 중인 생성 노드에 맞게 연결해야 한다(7번 "출력 연결" 참고).

## 3. 5분 체험

1. **bbubbu Prompt Archive - Artwork Generator** 노드를 추가한다 (5번 "노드 추가" 참고)
2. 노드에서 아래 순서로 입력을 채운다 (각 항목의 의미는 6번 "입력 설명" 참고):
   - [ ] **subject** (필수, 멀티라인 텍스트) → 만들고 싶은 대상을 영문으로 직접 적는다
     (예: `a female warrior character`)
   - [ ] **theme** → `이집트 테마 (Egyptian Theme) [공용]` 선택
   - [ ] **asset_type** → `캐릭터 (Character) [공용]` 선택
   - [ ] **style** → `소셜카지노 게임 아트워크 - 캐주얼 2.5D ... [공용]` 선택
   - [ ] **quality** → `공용 품질 부스터 ... [공용]` 선택
3. 출력을 연결한다 (7번 "출력 연결" 참고)
4. **Queue Prompt** 버튼 클릭

`subject`만 빠뜨리지 않으면 첫 시도부터 결과가 나온다.

## 4. 노드 종류

| 만들고 싶은 것 | 사용할 노드 |
|---|---|
| 캐릭터/배경/슬롯 심볼/피처 오브젝트 전부 | **bbubbu Prompt Archive - Artwork Generator** (`asset_type`으로 구분) |
| 라이팅 프롬프트 조각만 별도로 | **bbubbu Prompt Archive - Lighting Builder** |

캐릭터/배경/아이템은 별도 노드가 아니라, Artwork Generator 하나에서 `asset_type` 선택으로 구분한다.

## 5. 노드 추가

캔버스 빈 곳을 **더블클릭** → 검색창에 `Prompt Archive` 입력 → 원하는 이름 클릭.

## 6. 입력 설명

Artwork Generator는 `subject` 하나만 필수이고 나머지는 전부 optional 콤보박스다. 안 쓸 항목은
기본값 `선택 안 함`으로 두면 된다.

| 항목 | 의미 | 추천 사용법 |
|---|---|---|
| **subject** | 만들고 싶은 대상(자유 입력) | **반드시 입력.** 안 쓰면 그 외 항목만으로는 대상이 정해지지 않는다 |
| **theme** | 세계관/테마 (이집트, 바이킹, 드래곤 등) | 특정 세계관을 원할 때 선택 |
| **sub_theme** | theme에 종속된 2단계 세부 테마 | theme을 먼저 고르면 그에 맞는 목록만 자동으로 갱신됨 |
| **asset_type** | 캐릭터/배경/슬롯 심볼/피처 오브젝트 구분 | 거의 항상 선택 권장 |
| **role** | 심볼 등급(로우/미드/하이/스캐터/와일드/잭팟) | 슬롯 심볼을 만들 때 선택 |
| **body_type** | 캐릭터 체형(날씬함/아담함/보통/다부짐/근육질/풍만함/볼륨감) | style과 별개로 체형만 바꾸고 싶을 때 선택(아래 "Body Type 참고" 참고) |
| **material** | 재질(금속/보석/나무 등) modifier | 특정 재질감을 강조하고 싶을 때 선택 |
| **composition** | 화면 배치 modifier | 구도를 특정하고 싶을 때 선택 |
| **style** | 아트 스타일/화풍 | 그림체를 통일하고 싶으면 선택 (권장) |
| **lighting** | Artwork Generator 자체의 단일 조명 옵션 | 분위기를 간단히 더하고 싶을 때 선택(Lighting Builder와는 별개 — 10번 참고) |
| **camera** | 레거시 카메라(각도+거리 결합형) | 신규 camera_angle/shot_distance/gaze_direction을 안 쓸 때만 사용 |
| **camera_angle** / **shot_distance** / **gaze_direction** | 카메라 각도/촬영 거리/시선 방향을 따로따로 지정 | 구도를 세밀하게 통제하고 싶으면 이 3개를 권장(레거시 camera와 같이 써도 겹치는 부분은 자동으로 정리됨) |
| **quality** | 품질 부스터 | 거의 항상 선택 권장 — 결과 품질이 좋아짐 |
| **negative** | 네거티브 프롬프트 | 모델이 지원하면 선택 (9번 "모델별 주의사항" 참고) |

각 항목은 `이름 [최상위 폴더명]` 형식으로 표시된다. 2026-12-10부로 거의 모든 카테고리가 `공용`으로
통합되어 있어 지금은 대부분 `[공용]`으로 끝난다. 원하지 않는 항목은 `선택 안 함`으로 둔다.

### Body Type 참고

- **화면 표시 위치**: `body_type`은 UI에서 `asset_type` 바로 다음, `role` 바로 위에 보인다
  (표시 순서만 조정된 것 — 내부 positive 병합 순서는 그대로 `role → body_type → material`).
- `body_type`은 `style`과 **독립적인** modifier다. 기본값 `선택 안 함`이면 기존 생성 동작과
  완전히 동일하게 동작한다.
- 옵션: Slender(날씬한 체형) / Petite(아담한 체형) / Average(보통 체형) / Stocky(다부진 체형) /
  Muscular(근육질 체형) / Fuller Figure(풍만한 체형) / Curvy Figure(볼륨감 있는 체형).
- **Curvy Figure는 성인 여성 캐릭터 전용**이다. `subject`의 나이·성별을 코드가 자동으로
  판별하지 않으므로, 미성년/아동형 캐릭터를 묘사하는 `subject`에는 이 옵션을 선택하지 않는다.
  노출 수위는 쇄골·어깨선 정도로 제한돼 있고 직접적인 성적 표현은 쓰지 않았다.
- `subject`에 이미 체형이나 의상을 구체적으로 적어뒀다면 그 지시가 `body_type`보다 우선한다 —
  둘이 서로 다른 내용을 가리키는 조합(예: `subject`="마른 체형" + `body_type`=Muscular)은
  피하는 게 좋다. 코드가 자동으로 충돌을 해결해주지는 않는다.
- `body_type`을 고른다고 `subject`에 없던 성별·나이 정보가 임의로 채워지지는 않는다 — 체형
  묘사 문구만 추가될 뿐이다.
- 더 자세한 내용은 [README.md](../README.md)의 "Body Type (체형)" 절을 참고.

### 캐주얼 2.5D Style 참고

- `style` 입력의 "소셜카지노 게임 아트워크 - 캐주얼 2.5D"는 현재 **v10**이 적용되어 있다.
- Artwork Generator에서 이 Style을 선택하면 v10 positive가 **자동으로** 결합된다 — 별도로
  긴 프롬프트를 타이핑할 필요가 없다.
- v10은 기존에 등록된 테마뿐 아니라 앞으로 추가될 새로운 테마에도 범용 적용되도록 설계됐지만,
  모든 테마·피사체에서 100% 동일한 결과를 보장하지는 않는다.
- 다른 Style들은 이번 변경 대상이 아니며 기존 그대로다.
- 더 자세한 내용은 [README.md](../README.md)의 "Style 참고사항" 절을 참고.

**초보자가 가장 많이 하는 실수**

- [ ] **subject를 비워둠** → `subject`는 필수 입력이다. theme/style만으로는 대상이 정해지지 않는다
- [ ] **theme만 선택하고 style/quality를 안 넣음** → 결과가 밋밋하고 약해진다. **최소 subject + style + quality**를 함께 쓰는 걸 권장
- [ ] **negative를 지원하지 않는 모델에 negative를 공들여 고름** → 반영이 안 된다 (9번 참고)
- [ ] **새 프롬프트를 만들고 검사 없이 바로 씀** → JSON 문법 오류가 하나라도 있으면 그 카테고리 드롭다운 전체가 사라질 수 있다. 저장 후 JSON 문법이 올바른지(쉼표/따옴표/괄호 등) 다시 한번 확인

## 7. 출력 연결

Artwork Generator 오른쪽에 아래 10개 출력 핀이 순서대로 있다.

| 출력 | 연결할 곳 |
|---|---|
| `positive` | CLIP Text Encode (Positive Prompt)의 text 입력, 또는 API 계열 모델 노드의 prompt 입력 |
| `negative` | CLIP Text Encode (Negative Prompt)의 text 입력 (모델별 지원 여부는 9번 참고) |
| `tags` | 참고용 텍스트 — 굳이 안 써도 됨 |
| `steps` / `cfg` / `sampler_name` / `scheduler` | KSampler의 동일한 이름의 위젯 (아래 참고) |
| `width` / `height` | 생성 노드의 해상도 입력(지원하는 경우) |
| `reference_image` | `image` 입력으로 연결한 이미지를 가공 없이 그대로 돌려주는 출력 (아래 "참조 이미지로 연결하기" 참고) |

`steps`/`cfg`/`sampler_name`/`scheduler`는 **고정 기본값**(`steps=30`, `cfg=3.5`, `sampler_name=euler`,
`scheduler=simple`)을 그대로 출력한다 — 선택한 개별 JSON 파일의 `settings` 값은 읽지 않는다. 필요하면
KSampler 쪽 위젯을 우클릭 → Convert widget to input으로 바꿔 연결한다. API 계열 모델(Nano-Banana/
GPT-Image/Seedream 등)은 KSampler 자체를 안 쓰므로 이 4개는 연결하지 않아도 된다.

### 참조 이미지로 연결하기 (GPT Image 등 이미지 편집 지원 모델)

Artwork Generator의 `image` 입력은 해상도 자동 계산(`resolution_mode = Auto from Image`)뿐 아니라,
연결한 이미지를 `reference_image` 출력으로 그대로 전달하는 용도로도 쓸 수 있다. 원본 이미지를
참조/편집하고 싶으면 다음과 같이 연결한다.

```
Load Image → Artwork Generator.image
Artwork Generator.reference_image → OpenAI GPT Image 2.6.images / image_1
Artwork Generator.positive → OpenAI GPT Image 2.6.prompt
```

`image`를 연결하지 않으면 `reference_image`는 빈 값(연결 안 함과 동일)으로 출력되며, 이 경우 GPT
Image는 참조 이미지 없이 순수 텍스트 생성으로 동작한다.

## 8. 실전 예제

**추천 조합 (subject / theme / style / quality)**

| 테마 | subject | theme | style | quality |
|---|---|---|---|---|
| 이집트 | `a female warrior character` | `이집트 테마 [공용]` | `소셜카지노 게임 아트워크 - 캐주얼 2.5D ... [공용]` | `공용 품질 부스터 ... [공용]` |
| 바이킹 | `a female Viking warrior character` | `바이킹 테마 [공용]` | 위와 동일 | 위와 동일 |
| 드래곤 | `a dragon monster character` | `드래곤 테마 [공용]` | 위와 동일 | 위와 동일 |

**전체 워크플로우 만들기 — 이집트 여성 전사 캐릭터**

1. **bbubbu Prompt Archive - Artwork Generator** 노드를 추가한다
2. `subject` → `a female warrior character` 입력
3. `theme`/`asset_type`/`style`/`quality` → 위 "이집트" 조합대로 선택
4. 나머지(camera_angle/shot_distance/gaze_direction/negative 등)는 원하면 추가로 고르고, 아니면
   `선택 안 함`으로 둔다
5. 7번 "출력 연결"대로 연결 후 Queue Prompt 실행

## 9. 모델별 주의사항

아래 표는 문서 작성 시점의 참고 정보입니다. Negative Prompt 지원 여부는 이미지 생성 모델의
버전과 ComfyUI 노드 구현에 따라 달라질 수 있으므로, 실제 사용하는 모델과 워크플로우에서
확인하세요.

| 모델 | negative 지원 |
|---|---|
| Qwen-Image | ✅ 사용됨 |
| Flux2-Klein | ✅ 사용됨 (단, 사용 중인 워크플로우가 distilled 버전이면 실제로는 반영 안 될 수 있음 — 확인 필요*) |
| Nano-Banana | ❌ 미사용 |
| Seedream | ❌ 미사용 |
| Z-Image | ❌ 미사용 |
| GPT-Image 계열 | ❌ 미사용 |

\* Flux2-Klein은 공식 base 워크플로우엔 negative 노드가 있지만, 실제 저장된 distilled 워크플로우에는 없어서
아직 확정되지 않은 부분이다.

## 10. Lighting Builder 사용법

**bbubbu Prompt Archive - Lighting Builder**는 Artwork Generator와 완전히 **별도의 노드**다.

- 입력: `light_type`, `primary_color`, `secondary_light`, `secondary_color`, `direction`, `intensity`,
  `reflection`, `bloom`(전부 optional 콤보박스), `custom_lighting`(자유 입력 텍스트)
- 출력: `positive`, `tags` 2개뿐(steps/cfg 등 생성 설정 출력 없음)
- **Artwork Generator의 `positive`에 자동으로 합쳐지지 않는다.** 둘 다 쓰고 싶으면 그래프에서
  `Text Concatenate`류 노드로 두 `positive`를 직접 이어붙인 뒤, 그 결과를 CLIP Text Encode에
  연결해야 한다.
- Artwork Generator 자체에도 `lighting`이라는 별도 입력이 있는데, 이건 Lighting Builder와는 다른
  단일 조명 modifier다 — 둘을 같이 쓸 수도 있다.

## 11. 문제 해결

- **드롭다운에 원하는 항목이 안 보임** → 새로 만든 프롬프트 JSON의 문법 오류(쉼표/따옴표/괄호 등)가
  없는지 확인 (오류가 하나라도 있으면 그 카테고리 전체가 안 보일 수 있음), 그리고 브라우저를
  새로고침했는지 확인
- **결과물이 이상함** → `subject`를 제대로 입력했는지, 원하는 모델의 체크포인트가 실제로 로드되어 있는지 확인
- **노드 자체가 안 보임** → ComfyUI를 재시작해야 새 노드가 반영된다 (드롭다운 "목록"은 재시작 없이,
  브라우저 새로고침만으로 갱신되지만, 노드 코드 자체를 고쳤을 때는 재시작 필요)

## 12. 다음 단계

5분 체험을 마쳤다면 아래를 차례로 시도해보자.

- [ ] **새 프롬프트 만들기** — `prompts/공용/slot_templates/`의 템플릿을 복사해서 시작 ([PROMPT_MANAGEMENT_SCHEMA.md](PROMPT_MANAGEMENT_SCHEMA.md) 참고)
- [ ] **PromptArchive에 등록하기** — 알맞은 카테고리 폴더에 저장하고 브라우저를 새로고침하면
      ComfyUI 재시작 없이 드롭다운에 바로 나타남
- [ ] **저장 직후 JSON 문법 재확인하기** — 쉼표/따옴표/괄호 등 문법 오류가 하나라도 있으면 그
      카테고리 드롭다운 전체가 사라질 수 있으니 습관적으로 다시 확인
