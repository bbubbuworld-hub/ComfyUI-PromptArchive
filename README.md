# ComfyUI-PromptArchive

`prompts/` 폴더(이 커스텀 노드 폴더 바로 아래)에 저장된 프롬프트 `.json`을 워크플로우에서 바로
불러와, 카테고리별로 조립해서 `positive`/`negative`를 자동으로 합쳐주는 커스텀 노드입니다.

이 노드 폴더 하나만 옮겨도(git clone/zip 등) 코드와 데이터가 항상 같이 움직입니다 — 다른 PC나
다른 사용자에게 공유할 때 `prompts/`를 따로 챙길 필요가 없습니다.

## License / 라이선스

이 저장소는 [`LICENSE`](LICENSE)에 명시된 **Custom License**를 따릅니다(오픈소스 라이선스가
아닙니다). 설치와 사용은 무료로 허용되지만, 소스 코드와 기본 제공 프롬프트의 무단 수정·재배포는
금지됩니다. 직접 작성한 프롬프트(subject 등)와 생성된 이미지의 이용은 이 라이선스의 제한을
받지 않습니다 — 자세한 내용은 `LICENSE` 파일을 참고하세요.

## Sample Artwork / 샘플 결과 이미지

Example outputs demonstrating character artwork and background environments across different
themes. Images are illustrative results; the custom nodes assemble prompts and do not include an
image-generation model. / 여러 테마의 캐릭터 및 배경 생성 예시입니다. 본 노드는 프롬프트를
조합하며 이미지 생성 모델을 포함하지 않습니다.

Additional examples below also demonstrate style comparison and camera-angle control. / 아래에는
화풍 비교와 카메라 구도 제어 예시도 함께 포함되어 있습니다.

### Style Comparison / 화풍 비교

| Genie Lamp — Casual 2.5D | Genie Lamp — Semi-Realistic | Genie Lamp — Realistic |
|:---:|:---:|:---:|
| <img src="examples/genie_lamp_casual_25d.webp" alt="Genie lamp in casual 2.5D style" width="280"> | <img src="examples/genie_lamp_semi_realistic.webp" alt="Genie lamp in semi-realistic style" width="280"> | <img src="examples/genie_lamp_realistic.webp" alt="Genie lamp in realistic style" width="280"> |

### Characters / 캐릭터

| Greek Zeus | Egyptian Queen | Pirate Captain |
|:---:|:---:|:---:|
| <img src="examples/greek_zeus.webp" alt="Greek mythology Zeus character" width="280"> | <img src="examples/egyptian_queen.webp" alt="Ancient Egypt queen character" width="280"> | <img src="examples/pirate_captain.webp" alt="Pirate captain character" width="280"> |

| Roman Commander | Classic Vegas Host | Western Cowgirl |
|:---:|:---:|:---:|
| <img src="examples/roman_commander.webp" alt="Roman commander character" width="280"> | <img src="examples/vegas_host.webp" alt="Classic Vegas host character" width="280"> | <img src="examples/western_cowgirl.webp" alt="Western cowgirl character" width="280"> |

| Dragon Queen | Safari Woman | Miner Character |
|:---:|:---:|:---:|
| <img src="examples/dragon_queen.webp" alt="Dragon queen character" width="280"> | <img src="examples/safari_woman.webp" alt="Safari woman character" width="280"> | <img src="examples/miner_character.webp" alt="Mascot miner character" width="280"> |

### Camera Angles / 카메라 구도

| Treasure Chest — Vertical Top View | Treasure Chest — Isometric View |
|:---:|:---:|
| <img src="examples/treasure_chest_top_view.webp" alt="Treasure chest, vertical top-down camera angle" width="320"> | <img src="examples/treasure_chest_isometric.webp" alt="Treasure chest, isometric camera angle" width="320"> |

| Pirate Captain — Low Angle | Pirate Captain — Rear / Three-Quarter Rear View |
|:---:|:---:|
| <img src="examples/pirate_captain_low_angle.webp" alt="Pirate captain, low camera angle" width="280"> | <img src="examples/pirate_captain_rear_view.webp" alt="Pirate captain, rear three-quarter camera angle" width="280"> |

### Backgrounds / 배경

| Egyptian Temple | Viking Frozen Coast |
|:---:|:---:|
| <img src="examples/egyptian_temple.webp" alt="Ancient Egypt temple background" width="420"> | <img src="examples/viking_frozen_coast.webp" alt="Viking frozen coastal landscape background" width="420"> |

### Environments & Props / 배경·소품

| Blacksmith Workshop — Isometric | Alchemist Workbench |
|:---:|:---:|
| <img src="examples/blacksmith_workshop_isometric.webp" alt="Blacksmith workshop, isometric view" width="320"> | <img src="examples/alchemist_workbench_isometric.webp" alt="Alchemist workbench, isometric-style view" width="320"> |

*Example images are AI-generated. Results vary by connected image model, prompts, and settings. /
예시 이미지는 AI 생성 결과이며 모델 및 설정에 따라 결과가 달라질 수 있습니다.*

## 설치 방법

### 방법 1: Git Clone

```
cd ComfyUI/custom_nodes
git clone https://github.com/bbubbuworld-hub/ComfyUI-PromptArchive.git
```

### 방법 2: GitHub ZIP 다운로드

1. GitHub 저장소 페이지에서 **Code → Download ZIP**을 클릭합니다.
2. 압축을 풀면 보통 `ComfyUI-PromptArchive-main`처럼 이름 뒤에 브랜치명이 붙은 폴더가 생깁니다.
   `ComfyUI-PromptArchive`로 이름을 바꿔도 되고 그대로 둬도 동작에는 지장이 없습니다.
3. 이 폴더 **전체**를 `ComfyUI/custom_nodes/` 바로 아래에 넣습니다. 최종 경로가
   `ComfyUI/custom_nodes/ComfyUI-PromptArchive/nodes.py`처럼 `nodes.py`가 `custom_nodes` 바로
   아래 한 단계 폴더 안에 있어야 합니다 — 압축 해제 과정에서 폴더가 한 겹 더 중첩되지 않도록
   주의하세요.

### ComfyUI 재시작

설치 후에는 **ComfyUI를 완전히 종료했다가 다시 실행**해야 새 노드가 등록됩니다. 브라우저만
새로고침해서는 반영되지 않습니다.

### 노드 찾기

ComfyUI 캔버스 빈 곳을 **더블클릭** → 검색창에 `Prompt Archive` 입력 → **bbubbu Prompt Archive -
Artwork Generator** 또는 **bbubbu Prompt Archive - Lighting Builder**를 클릭해 추가합니다.

### 기본 사용 예시

1. **bbubbu Prompt Archive - Artwork Generator** 노드를 추가합니다.
2. `subject`에 `a female warrior character`처럼 만들고 싶은 대상을 영문으로 입력합니다(필수).
3. `theme`/`style`/`quality` 등 나머지 입력은 원하는 값으로 선택합니다(안 골라도 동작합니다).
4. 노드가 출력하는 `positive`를 사용 중인 이미지 생성 노드의 prompt 입력에 연결합니다 —
   체크포인트 기반 모델이면 `CLIPTextEncode`의 `text` 입력에, API 기반 모델(GPT Image, Seedream
   등)이면 그 노드 자체의 prompt 입력에 직접 연결합니다. 더 자세한 연결 방법은 아래
   "노드 1: Artwork Generator"와 "출력 연결" 절을 참고하세요.

### 이미지 생성 모델에 대한 중요 안내

**PromptArchive는 프롬프트 텍스트를 조합해주는 노드일 뿐, 이미지 생성 모델 자체는 포함하지
않습니다.** GPT Image, Seedream, Nano-Banana 같은 API 기반 생성 노드를 쓰려면:

- 해당 생성 노드가 ComfyUI에 별도로 설치되어 있어야 합니다.
- 해당 서비스의 계정·접근 권한이 필요하며, 크레딧 또는 별도 과금이 발생할 수 있습니다.
- 모델마다 prompt를 받는 입력 방식이 다르므로(텍스트 필드, 이미지 소켓 등) 사용 중인 생성
  노드에 맞게 연결해야 합니다.

체크포인트 기반 로컬 모델(Qwen-Image, Flux2-Klein 등)을 쓸 경우에도 해당 체크포인트는
PromptArchive와 별도로 준비·로드되어 있어야 합니다.

### 설치 후 노드가 보이지 않을 때

- ComfyUI를 **완전히 재시작**했는지 확인하세요(새로고침만으로는 반영되지 않습니다).
- 폴더 경로가 `ComfyUI/custom_nodes/ComfyUI-PromptArchive/nodes.py`처럼 한 단계로 되어 있는지
  확인하세요(ZIP 압축 해제 시 폴더가 한 겹 더 중첩되는 실수가 흔합니다).
- ComfyUI를 실행한 콘솔/터미널 로그에 이 노드를 로딩하는 중 에러가 출력되지 않았는지 확인하세요.

## 제공하는 노드 2개

| 노드 | 역할 |
|---|---|
| **bbubbu Prompt Archive - Artwork Generator** | subject(자유 입력)를 중심으로 테마/에셋 유형/재질/화풍/조명/카메라/품질 등 modifier를 골라 조합하는 메인 노드 |
| **bbubbu Prompt Archive - Lighting Builder** | 라이팅 프롬프트 조각(주광/색/보조광/방향/강도/반사광/블룸)만 전문으로 조합하는 독립 보조 노드 |

## Image Model Compatibility / 이미지 모델 호환성

PromptArchive is currently designed and optimized primarily for OpenAI GPT Image models.

While other image-generation models may also be used, prompt interpretation, style consistency,
and output quality may vary.

Future development will focus on expanding compatibility and optimizing PromptArchive for a
broader range of image-generation models.

PromptArchive는 현재 OpenAI GPT Image 모델을 우선 기준으로 설계하고 최적화한 커스텀 노드입니다.

다른 이미지 생성 모델에서도 사용할 수 있지만, 모델에 따라 프롬프트 해석, 스타일 일관성 및 이미지
생성 품질에 차이가 있을 수 있습니다.

향후 다양한 이미지 생성 모델에 대한 호환성과 최적화를 확대하여 범용성을 높여갈 계획입니다.

## 노드 1: Artwork Generator (빠른 사용법)

1. ComfyUI 캔버스에 **bbubbu Prompt Archive - Artwork Generator** 노드를 추가합니다.
2. `subject`(필수, 멀티라인 텍스트)에 만들고 싶은 대상을 영문으로 직접 적습니다.
   - 예: `a female warrior character`
3. 나머지는 전부 optional 콤보박스이며, 안 쓸 항목은 기본값 `선택 안 함`으로 두면 됩니다.
   - `theme`, `sub_theme`, `asset_type`, `role`, `material`, `composition`, `style`, `lighting`,
     `camera`, `quality`, `negative`, `camera_angle`, `shot_distance`, `gaze_direction`
4. 노드가 출력하는 `positive`/`negative`는 **이미 다 합쳐진 완성 문자열**입니다. 그대로
   `CLIPTextEncode`의 `text` 입력이나 API 계열 모델 노드의 prompt 입력에 연결하면 됩니다.
5. `steps`/`cfg`/`sampler_name`/`scheduler`는 이 노드의 **고정 기본값**
   (`steps=30`, `cfg=3.5`, `sampler_name=euler`, `scheduler=simple`)을 그대로 출력합니다 —
   선택한 개별 파일의 `settings` 값은 읽지 않습니다. 필요하면 `KSampler`의 해당 위젯을
   우클릭 → **Convert widget to input**으로 바꿔 연결하세요. API로 호출하는 모델
   (Nano-Banana/GPT-Image-2/Seedream 등)은 KSampler 자체를 안 쓰므로 이 4개 출력은
   연결하지 않아도 됩니다.
6. `width`/`height`(INT, 8·9번째 출력)는 실제 생성 노드의 해상도 입력에 연결하는 순수
   픽셀 값입니다 — 아래 "해상도 제어" 항목 참고.

### 입력 상세

- 카테고리: `bbubbu/Prompt Archive`
- 필수: `subject` (STRING, 멀티라인)
- optional(값을 고르는 자리마다 해당 카테고리 폴더의 파일 목록이 표시됩니다):

| 입력 | 참조 폴더 | 설명 |
|---|---|---|
| `theme` | `prompts/공용/theme/` | 세계관·시대·문화 테마 |
| `sub_theme` | `prompts/공용/sub_theme/` | theme에 종속된 2단계 드롭다운. `theme`을 고르면 그 `theme_family`에 속하는 sub_theme만 자동으로 목록이 갱신됩니다(`/promptarchive/sub_themes` API + `web/dynamic_subtheme.js`) |
| `asset_type` | `prompts/공용/asset_type/` | 캐릭터/슬롯 심볼 등 에셋 유형 |
| `role` | `prompts/공용/role/` | 심볼 등급(로우/미드/하이/스캐터/와일드/잭팟) 등 |
| `body_type` | `prompts/공용/body_type/` | 캐릭터 체형(날씬함/아담함/보통/다부짐/근육질/풍만함/볼륨감). Style과 독립적으로 선택하는 modifier입니다 — 아래 "Body Type (체형)" 참고 |
| `material` | `prompts/공용/material/` | 금속/보석/나무 등 재질 |
| `composition` | `prompts/공용/composition/` | 화면 배치 |
| `style` | `prompts/공용/style/` | 화풍(렌더링 방식·재질 표현) |
| `lighting` | `prompts/공용/lighting/` | Artwork Generator 자체의 단일 조명 옵션(아래 Lighting Builder와는 별개) |
| `camera` | `prompts/공용/camera/` | 레거시 카메라(각도+거리 결합형, 13종). 기본값(`선택 안 함`)일 때는 UI에서 자동으로 숨겨집니다 — 아래 "Camera 시스템" 참고 |
| `quality` | `prompts/공용/quality/` | 해상도·디테일·완성도 향상 |
| `negative` | `prompts/공용/negative/` | 네거티브 프롬프트 |
| `camera_angle` | `prompts/공용/camera_angle/` | 카메라 각도만(9종) |
| `shot_distance` | `prompts/공용/shot_distance/` | 촬영 거리/프레이밍만(3종: 클로즈업/미디엄샷/전체 구도) |
| `gaze_direction` | `prompts/공용/gaze_direction/` | 시선 방향만(5종) |

그 외 해상도 관련 위젯: `aspect_ratio`, `resolution_preset`, `canvas_width`, `canvas_height`,
`resolution_mode`(`Manual`/`Auto from Image`), `auto_resolution`(`Original`/`2K`/`4K`), `image`
(IMAGE 소켓, Auto from Image 모드의 해상도 계산 및 `reference_image` 출력 패스스루에 사용).

### 출력

`positive`, `negative`, `tags`, `steps`, `cfg`, `sampler_name`, `scheduler`, `width`, `height`,
`reference_image`(총 10개, 이 순서로 고정).

### 병합 규칙 (positive)

```
subject → theme → sub_theme → asset_type → role → body_type → material → composition
       → style → lighting → camera → camera_angle → shot_distance → gaze_direction → quality
```

콤마+공백으로 이어붙이며, 선택 안 한(빈) 항목은 건너뜁니다.

### Body Type (체형)

- **화면 표시 위치**: `body_type` 위젯은 UI에서 `asset_type` 바로 다음, `role` 바로 위에
  표시됩니다(`web/reorder_body_type.js`가 순수 화면 표시 순서만 조정 — Python
  `INPUT_TYPES`/`MERGE_ORDER` 선언 순서나 저장 파일의 `widgets_values` 순서는 바뀌지
  않습니다). **positive 병합 순서는 기존대로 `role → body_type → material`**이며, 화면
  표시 위치와 병합 순서가 다를 수 있다는 점을 참고하세요.
- `body_type`은 Style과 **독립적인** modifier입니다 — Style(캐주얼 2.5D 등)을 바꾸지 않고 체형만
  따로 지정할 수 있습니다. 기본값은 `선택 안 함`이며, 미선택 시 기존 생성 동작과 완전히 동일합니다.
- 제공 옵션(전부 `prompts/공용/body_type/`): Slender(날씬한 체형), Petite(아담한 체형),
  Average(보통 체형), Stocky(다부진 체형), Muscular(근육질 체형), Fuller Figure(풍만한 체형),
  Curvy Figure(볼륨감 있는 체형).
- 각 옵션은 체형의 조형적 실루엣만 묘사하도록 작성되어 있고, "realistic anatomy"/"photorealistic
  proportions" 같은 반실사 유도 문구는 쓰지 않았습니다 — Style이 지정한 카툰 비율·재질 단순화·
  무외곽선 렌더링은 그대로 유지됩니다.
- **Curvy Figure는 성인 여성 캐릭터 전용 옵션**입니다. 이 노드는 `subject`의 나이·성별을
  코드로 판별하지 않으므로, 미성년/아동형 캐릭터를 묘사하는 `subject`에는 이 옵션을 선택하지
  마세요. 노출은 쇄골·어깨선 수준으로만 제한되어 있고 직접적인 성적 표현 문구는 포함하지
  않았습니다.
- `subject`에 이미 구체적인 체형이나 의상을 명시해 두었다면, `body_type`보다 `subject`의
  지시가 우선합니다 — 병합 순서상 `subject`가 항상 맨 앞에 오고, 코드가 자동으로 충돌을
  해결하지는 않으므로 상충하는 조합(예: `subject`="마른 체형의 캐릭터" + `body_type`=Muscular)은
  피하는 걸 권장합니다.
- 성별/나이 정보가 `subject`에 없다고 해서 임의로 성인 여성으로 바뀌지 않습니다 — `body_type`은
  어디까지나 체형 묘사 문구를 추가할 뿐, `subject`의 정체성 자체를 바꾸지 않습니다.

### Style 참고사항

- `prompts/공용/style/` 안의 "소셜카지노 게임 아트워크 - 캐주얼 2.5D" 화풍은 테마마다 재질 표현이
  갈리던 문제(모피·가죽·금속 등이 많은 테마에서 반실사로 보이던 현상)를 개선해 전 테마에 범용
  적용되도록 재작성된 상태입니다(`management.version` 10). 다른 화풍(실사/반실사/셀셰이딩·카툰/
  페인터리 3D/동화 일러스트)은 이번 작업에서 변경되지 않았습니다.
- 이건 프롬프트 텍스트 수준의 개선이라, 어떤 테마·피사체에서도 100% 동일한 결과를 보장하지는
  않습니다 — 새로운 테마나 피사체를 쓸 때는 실제 생성 결과를 확인하는 걸 권장합니다.
- Style 선택값에 따라 이미지 레퍼런스를 자동으로 연결해주는 기능은 아직 구현되어 있지 않습니다.
  현재는 전부 텍스트 프롬프트만으로 동작합니다.

### Camera 시스템 (레거시 camera + 신규 3종)

- **레거시 `camera`**(13종, 각도+거리가 한 파일에 결합된 형태)는 삭제되지 않고 그대로 남아있습니다.
  다만 UI에서는 값이 `선택 안 함`이면 자동으로 숨겨지고(`web/legacy_camera_hide.js`), 과거에
  저장한 워크플로우에서 실제로 `camera` 값을 쓰고 있었다면 그 값 그대로 보이고 정상 동작합니다.
- **신규 `camera_angle`/`shot_distance`/`gaze_direction`**(공식 카메라 제어 체계, 총 17종)을
  함께 선택하면, 레거시 `camera`의 내용 중 **겹치는 부분(각도/거리/시선)만** 자동으로 제거되고
  나머지는 그대로 유지됩니다 — 둘을 섞어 써도 중복되지 않습니다.
- `camera_angle=완전 후면`처럼 얼굴 자체가 보이지 않는 각도에서 `gaze_direction=카메라 응시`를
  동시에 선택하면, 물리적으로 모순이라 시선 지시가 자동으로 제외되고 콘솔에 안내 메시지가
  출력됩니다.
- `gaze_direction`을 선택하면 `asset_type`의 기본 문구(`making direct eye contact with the
  viewer`)가 자동으로 제거되어 서로 다른 시선 지시가 동시에 들어가지 않습니다.
- 신규 체계를 전혀 쓰지 않는 완전 레거시 워크플로우는 이 로직들의 영향을 받지 않고 예전과
  100% 동일하게 동작합니다.

### 해상도 제어 (`resolution_mode`)

- `Manual`(기본값): `aspect_ratio`/`resolution_preset`을 고르면 `canvas_width`/`canvas_height`가
  자동 계산됩니다(`web/dynamic_canvas_size.js`). 둘 다 `Custom`이면 직접 입력한 값을 그대로 씁니다.
- `Auto from Image`: `image` 소켓에 연결된 이미지의 실제 크기를 읽어 `canvas_width`/`canvas_height`를
  덮어씁니다. `auto_resolution=Original`이면 원본 크기 그대로, `2K`/`4K`면 긴 변을 2048/4096
  기준으로 비율 유지 스케일링합니다. `image`가 연결되지 않았으면 에러 없이 Manual 값을 그대로 씁니다.
- `width`/`height` 출력은 positive/tags에는 반영되지 않는 순수 픽셀 값이며, 다운스트림 생성
  노드의 폭/높이 입력에 직접 연결하는 용도입니다. Nano Banana(aspect_ratio 문자열만 받음),
  GPT-Image 계열(size 프리셋 문자열 방식)처럼 raw width/height 입력이 없는 모델에는 직접
  연결할 수 없습니다 — 이건 각 다운스트림 노드의 구조적 제약입니다.
- `reference_image` 출력은 `image` 입력으로 연결된 이미지를 가공 없이 그대로 전달합니다.
  GPT Image 등 참조 이미지 기반 편집을 지원하는 모델 노드의 이미지 입력에 연결하면 됩니다.
  `image`를 연결하지 않았으면 `reference_image`는 빈 값으로 출력됩니다.

## 노드 2: Lighting Builder

- 카테고리: `bbubbu/Prompt Archive`
- 캐릭터/아이템/심볼 등에 적용할 **라이팅 프롬프트 조각만** 조합하는 독립 보조 노드입니다.
  테마/구도/카메라/화풍/품질/캐릭터 정체성은 포함하지 않습니다.
- 입력(전부 optional, `prompts/공용/` 아래 해당 폴더 참조):
  `light_type`(`lighting_type/`), `primary_color`/`secondary_color`(둘 다 `lighting_color/`
  폴더를 공유 참조), `secondary_light`(`lighting_secondary/`), `direction`(`lighting_direction/`),
  `intensity`(`lighting_intensity/`), `reflection`(`lighting_reflection/`), `bloom`(`lighting_bloom/`),
  그리고 자유 입력 `custom_lighting`(STRING).
- 병합 순서: `light_type → primary_color → secondary_light → secondary_color → direction
  → intensity → reflection → bloom → custom_lighting`
- 출력은 `positive`, `tags` **2개뿐**입니다(steps/cfg/sampler/scheduler 없음 — 이 노드는
  생성 설정을 결정하지 않습니다).
- **이 노드의 출력은 Artwork Generator 안에 자동으로 합쳐지지 않습니다.** 두 노드를 함께
  쓰려면 그래프에서 직접 텍스트 결합(예: `Text Concatenate`류 노드)으로 두 `positive`를
  이어붙여야 합니다.

## 폴더/카테고리 구조

프롬프트는 전부 `prompts/공용/<카테고리>/*.json`에 있습니다(2026-12-10부터 모든 카테고리가
모델 공용으로 통합됨). `character`/`background`/`misc` 폴더도 과거 데이터로 남아있지만,
현재 어떤 노드도 참조하지 않는 레거시(고아) 상태입니다 — 삭제되지 않았을 뿐 신규 작성 대상이
아닙니다. `_archived/`, `_template/` 폴더는 노드가 스캔할 때 자동으로 제외됩니다.

드롭다운에 표시되는 이름은 `JSON의 name 필드 [최상위 폴더명]` 형식입니다(같은 이름이 여러
폴더에 있으면 `(2)`처럼 번호가 붙습니다).

## 프롬프트 파일 스키마 (핵심 필드만)

```json
{
  "name": "표시 이름 (한글/영문 병기)",
  "model": "공용",
  "category": "style",
  "positive": "...",
  "negative": "...",
  "tags": ["...", "..."],
  "settings": {
    "cfg": 3.5,
    "steps": 25,
    "sampler_name": "euler",
    "scheduler": "simple"
  },
  "notes": "...",
  "source": "...",
  "created": "2026-12-10",
  "slot": { "...": "슬롯게임 메타데이터" },
  "management": { "...": "id/version/history 등, docs/PROMPT_MANAGEMENT_SCHEMA.md 참고" }
}
```

`positive`/`negative`/`tags`만 노드 출력(병합)에 실제로 쓰입니다. `settings`는 Artwork
Generator에서는 아예 읽히지 않고(고정 기본값 사용), `notes`/`source`/`created`/`slot`/
`management`는 사람이 읽기 위한 메타데이터입니다. `management` 필드 상세 스키마는
[docs/PROMPT_MANAGEMENT_SCHEMA.md](docs/PROMPT_MANAGEMENT_SCHEMA.md)를 참고하세요. 초보자용
단계별 사용법은 [docs/NODE_USAGE_GUIDE.md](docs/NODE_USAGE_GUIDE.md)에 따로 정리되어 있습니다.

## 동작 방식

노드가 로드될 때마다 `prompts/` 폴더를 재귀 스캔해서 콤보박스 목록을 만듭니다. 새 `.json`을
추가한 뒤에는 브라우저를 새로고침해야 콤보박스 목록에 반영됩니다. 이미 캔버스에 올려둔 노드는
새로고침해도 예전 목록을 그대로 들고 있을 수 있으니, 필요하면 노드를 삭제 후 새로 추가하세요.

카테고리 필터링은 파일 경로의 바로 위 폴더명(`공용/카테고리/파일명.json`의 `카테고리` 부분)을
기준으로 합니다.
