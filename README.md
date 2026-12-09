# ComfyUI-PromptArchive

`../../prompts/` 폴더에 저장된 프롬프트(.json)를 워크플로우에서 바로 불러와, 카테고리별로 조립해서
`positive`/`negative`를 자동으로 합쳐주는 커스텀 노드입니다.

## 빠른 사용법 (5분 요약)

1. ComfyUI 캔버스에 **Prompt Archive Loader** 노드를 하나 추가합니다.
2. `prompt_file`(필수)에서 캐릭터/스타일 등 메인이 되는 프롬프트를 고릅니다.
   - 예: `Qwen-Image/character/슬롯_마녀_독사과.json`
3. 필요하면 아래 7개 optional 콤보박스에서 원하는 걸 골라 조합합니다. 안 쓸 항목은
   기본값인 `(사용 안함 / none)`으로 두면 됩니다.
   - `character_file`, `theme_file`, `style_file`, `quality_file`, `lighting_file`, `camera_file`, `negative_file`
4. 노드가 출력하는 `positive`/`negative`는 **이미 다 합쳐진 완성 문자열**입니다. 그대로
   `CLIPTextEncode`의 `text` 입력에 연결하면 됩니다. 별도로 `Text Concatenate` 노드를 쓸 필요가 없습니다.
5. `steps`/`cfg`/`sampler_name`/`scheduler`는 `KSampler`의 해당 위젯을 각각 우클릭 →
   **Convert widget to input**으로 바꾼 뒤 연결하세요. (Nano-Banana/GPT-Image-2/Seedream처럼
   API로 호출하는 모델은 KSampler 자체를 안 쓰므로 이 4개 출력은 연결하지 않아도 됩니다.)

이게 전부입니다. 아래는 각 항목의 정확한 동작 방식과 카테고리 정의입니다.

## 노드: Prompt Archive Loader

- 카테고리: `prompt_archive`
- 입력:
  - `prompt_file` (필수, 콤보박스) — `prompts/` 폴더를 재귀 스캔한 전체 `모델/카테고리/파일명.json` 목록. 메인 프롬프트(보통 character나 style)를 고르는 자리입니다.
  - `character_file` (선택) — `character/` 폴더의 파일만 표시
  - `theme_file` (선택) — `theme/` 폴더의 파일만 표시
  - `style_file` (선택) — `style/` 폴더의 파일만 표시
  - `quality_file` (선택) — `quality/` 폴더의 파일만 표시
  - `lighting_file` (선택) — `lighting/` 폴더의 파일만 표시
  - `camera_file` (선택) — `camera/` 폴더의 파일만 표시
  - `negative_file` (선택) — `negative/` 폴더의 파일만 표시
  - 7개 optional 입력은 전부 기본값이 `(사용 안함 / none)`이며, 안 고르면 병합에서 빠집니다.
- 출력:
  - `positive` (STRING) — 아래 "병합 규칙" 순서로 합쳐진 문자열
  - `negative` (STRING) — 아래 "병합 규칙" 순서로 합쳐진 문자열
  - `tags` (STRING) — 선택된 모든 파일의 `tags`를 중복 제거해서 합친 문자열
  - `steps` (INT) — **오직 `prompt_file`(메인)의** `settings.steps` (없으면 기본값 20)
  - `cfg` (FLOAT) — **오직 `prompt_file`(메인)의** `settings.cfg` (없으면 기본값 7.0)
  - `sampler_name` — **오직 `prompt_file`(메인)의** `settings.sampler_name` (없거나 유효하지 않으면 기본값 `euler`)
  - `scheduler` — **오직 `prompt_file`(메인)의** `settings.scheduler` (없거나 유효하지 않으면 기본값 `simple`)

## 카테고리 역할 정의

새 프롬프트 `.json`을 작성할 때는 아래 역할 구분을 지켜야 병합했을 때 문장이 자연스럽습니다.

| 카테고리 | 포함해야 할 내용 | 포함하면 안 되는 내용 |
|---|---|---|
| `character` | 생물/인물/캐릭터의 외형·성격·의상·포즈 | 세계관, 화풍, 조명, 구도 |
| `theme` | 세계관·시대·문화·장식 요소 (예: 이집트, 바이킹, 추수감사절) | 캐릭터 고유 정보 |
| `style` | 렌더링 방식, 화풍, 재질 표현 | 캐릭터/테마/조명 정보 |
| `quality` | 해상도, 디테일, 선명도, 완성도 향상 요소 | 그 외 모든 것 |
| `lighting` | 광원 방향, 색, 분위기, 역광, 림라이트 | 그 외 모든 것 |
| `camera` | 정면/쿼터뷰/탑뷰/클로즈업/원근 등 시점과 구도 | 그 외 모든 것 |
| `negative` | 네거티브 프롬프트만 | positive에 들어갈 내용 |

`misc`, `background` 폴더도 아카이브에 존재하지만 전용 optional 입력은 없습니다 — 필요하면
`prompt_file`(메인) 자리에서 직접 고르세요.

## 병합 규칙

- **positive** = `prompt_file → character_file → theme_file → style_file → quality_file → lighting_file → camera_file` 순서로 이어붙임 (콤마+공백 구분, 빈 값은 건너뜀)
- **negative** = `prompt_file의 negative → negative_file의 negative` 순서로 이어붙임
- **tags** = 선택된 모든 파일(메인 + 7개 optional)의 `tags`를 등장 순서대로 중복 제거해서 합침
- **settings**(steps/cfg/sampler_name/scheduler) = `prompt_file`(메인)의 것만 사용. 나머지 파일의 settings는 전부 무시됨

## 워크플로우 연결 예시

**디퓨전 계열 (Qwen-Image, Flux, Flux2-Klein, Z-Image) — KSampler 사용**

```
Prompt Archive Loader
  prompt_file: 슬롯_마녀_독사과.json (character)
  quality_file: 공용_품질_부스터.json
  negative_file: 공용_네거티브.json
  lighting_file: 따뜻한_골든아워_역광.json
       │
       ├─ positive ──▶ CLIPTextEncode (positive) ──▶ KSampler.positive
       ├─ negative ──▶ CLIPTextEncode (negative) ──▶ KSampler.negative
       └─ steps/cfg/sampler_name/scheduler ──▶ KSampler (위젯을 입력으로 변환 후 연결)
```

**API 계열 (Nano-Banana, GPT-Image-2, Seedream) — KSampler 미사용**

이 모델들은 ComfyUI 안에서 노이즈를 깎는 방식이 아니라 외부 API로 텍스트를 보내 이미지를 받는 방식이라
KSampler 자체가 워크플로우에 없습니다. `positive`/`negative`만 해당 API 노드의 프롬프트 입력에 연결하고,
`steps`/`cfg`/`sampler_name`/`scheduler` 출력은 연결하지 않아도 됩니다 (연결할 대상이 없습니다).

## 동작 방식

체크포인트/로라 로더와 동일하게, 노드가 로드될 때마다 `prompts/` 폴더를 스캔해서 콤보박스 목록을 만듭니다.
`_template/` 폴더는 `prompt_file` 목록에서 제외됩니다. **새 `.json`을 추가한 뒤에는 브라우저를
새로고침**해야 콤보박스 목록에 반영됩니다 (ComfyUI 콤보박스 노드들의 공통 동작). 이미 캔버스에 올려둔
노드는 새로고침해도 예전 목록을 그대로 들고 있을 수 있으니, 필요하면 노드를 삭제 후 새로 추가하세요.

카테고리 필터링은 파일 경로의 바로 위 폴더명(`모델/카테고리/파일명.json`의 `카테고리` 부분)을
기준으로 합니다.

## 프롬프트 파일 스키마

```json
{
  "name": "표시 이름",
  "model": "SDXL",
  "category": "character",
  "positive": "...",
  "negative": "...",
  "tags": ["...", "..."],
  "settings": {
    "steps": 20,
    "cfg": 7.0,
    "sampler_name": "euler",
    "scheduler": "simple"
  },
  "notes": "...",
  "source": "...",
  "created": "2026-07-09"
}
```

`settings`는 선택 항목이며, 생략된 값이나 ComfyUI에 존재하지 않는 `sampler_name` / `scheduler` 값은
기본값(`20` / `7.0` / `euler` / `simple`)으로 대체됩니다. 단, `settings`는 `prompt_file`(메인)로
선택했을 때만 실제로 쓰입니다 — 다른 6개 optional 입력으로 고른 파일의 `settings`는 무시됩니다.

`positive` / `negative` / `tags` / `settings` 이외의 필드(`notes`, `source`, `created` 등)는 노드
출력에는 쓰이지 않고, 사람이 읽기 위한 메모입니다.

## 백업 파일 (nodes_before_*.py)

`bbubbuPromptArchiveArtworkGenerator`에 기능을 추가할 때마다, 반영 직전 `nodes.py` 상태를
타임스탬프 이름으로 스냅샷해둔 롤백 지점입니다. 각 파일은 해당 기능이 "아직 없던" 마지막 상태를
담고 있습니다. 2026-08-06~07 세션에서 Sub Theme → Canvas Size → Aspect Ratio/Resolution Preset →
Resolution Preset 확장까지 순서대로 추가되었고, 전부 검증 완료되어 현재 `nodes.py`에 반영된
상태입니다. 다음 안정화 기간(실사용 검증) 전까지는 삭제하지 않고 보관합니다.

| 파일 | 이 시점 이후 추가된 기능 |
|---|---|
| `nodes_before_subtheme_20260806_154209.py` | Theme → Sub Theme 2단계 종속 드롭다운, `/promptarchive/sub_themes` API |
| `nodes_before_canvas_size_20260807_104657.py` | `canvas_width`/`canvas_height` INT 입력 + `width`/`height` 출력 포트(8, 9번째) |
| `nodes_before_aspect_preset_20260807_115651.py` | `aspect_ratio`/`resolution_preset` 콤보 + `web/dynamic_canvas_size.js` (자동 계산 보조 UI) |
| `nodes_before_resolution_preset_ext_20260807_150031.py` | `resolution_preset`에 `3072`/`4096` 추가 |

`bbubbu_prompt_archive_backup.py`는 이 타임스탬프 백업들과 달리 "다음 기능 작업용 상시 작업본"이며,
평상시에는 `nodes.py`와 내용이 동일합니다.
