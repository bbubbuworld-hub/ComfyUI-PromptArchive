# 프롬프트 관리 메타데이터 (management) — PromptArchive v2 Final Schema

> **문서 관리 원칙**: 이 파일은 `ComfyUI-PromptArchive` 저장소의 공식 배포용 사본입니다.
> `claude_project/docs/`에도 같은 이름의 참고용 사본이 있으며, 두 위치는 자동으로 동기화되지
> 않습니다 — 내용을 수정할 때는 두 위치를 모두 확인하세요.

`slot`이 소셜카지노 슬롯게임 **도메인** 전용 분류라면, `management`는 도메인과 무관하게
**아카이브 전체(슬롯이든 아니든)**에 적용되는 시스템 레벨 관리 메타데이터다.
이 문서의 스키마는 **확정(Final)** — 이후 임의로 구조를 바꾸지 않는다.

```json
"management": {
  "id": "<UUID4>",
  "version": 1,
  "status": "draft | testing | approved | deprecated | archived",

  "workspace": {
    "id": "social-casino-slots",
    "name": "소셜카지노 슬롯게임 아카이브"
  },

  "project": null,
  "collection": null,

  "dependencies": [
    {
      "id": "<참조하는 다른 프롬프트의 management.id>",
      "relation": "requires | derived-from | variant-of | references | supersedes"
    }
  ],

  "history": [
    { "version": 1, "date": "YYYY-MM-DD", "change": "변경 내용 요약", "by": "user | claude" }
  ],

  "test_results": [],

  "assets": [
    { "path": "생성된 결과물 경로 또는 참조 ID", "created": "YYYY-MM-DD", "approved": true }
  ]
}
```

## 계층 구조: workspace / project / collection

세 단계로 나눈 이유는 이 아카이브가 앞으로 여러 슬롯게임 프로젝트를 다룰 수 있기 때문이다.

| 단계 | 의미 | 필수 여부 |
|---|---|---|
| **workspace** | 전체 아카이브/업무 도메인 (예: `social-casino-slots`) | 신규 슬롯 프롬프트는 기본 필수 |
| **project** | 개별 슬롯게임 프로젝트 (예: `533-zeus-thunderborn`) | 선택 — 특정 게임에 속하지 않으면 `null` |
| **collection** | 프로젝트 내부의 이벤트/릴리즈/테마팩/작업 배치 (예: `2026-launch-symbol-pack`) | 선택 — 배치 단위가 아니면 `null` |

`공용/theme`, 모델별 `style`/`lighting`/`camera`/`quality`/`negative`처럼 특정 게임에 속하지 않는
범용 프롬프트는 `project: null`, `collection: null`을 그대로 둔다.

## 필드별 설계 근거

| 필드 | 목적 | 비고 |
|---|---|---|
| `id` | 파일명/경로가 바뀌어도 변하지 않는 고유 식별자 | dependency/asset 참조는 전부 이 id 기준 |
| `version` / `status` | 파일 전체의 현재 버전·생애주기 | `history`를 스캔하지 않고 바로 읽는 "현재값". `slot`에는 두지 않음 |
| `workspace` / `project` / `collection` | 위 계층 구조 참고 | |
| `dependencies` | "이 프리셋은 이 테마+스타일에 의존한다" 같은 관계 추적 | relation 표준값은 아래 참고 |
| `history` | 파일 전체의 변경 이력 (누가/언제/왜, 그 시점의 version 기록) | |
| `test_results` | 실제 ComfyUI에서 생성해본 기록의 배열 | 아래 참고 — 신규 파일은 빈 배열로 시작 |
| `assets` | 완성 산출물과 프롬프트/버전의 역추적 연결 | 이미지 자체를 담지 않고 경로/참조만 |

## dependencies[].relation 허용값 (확정)

```
requires
derived-from
variant-of
references
supersedes
```

`supersedes`는 "이 프롬프트가 참조 대상을 대체한다"는 뜻이다. **`superseded-by`는 JSON에 직접 저장하지
않는다** — 역방향(무엇이 이걸 대체했는지)은 향후 registry/index가 `supersedes` 관계를 역으로 조회해서
계산한다. 양방향을 수동 입력하면 두 값이 어긋나는 문제가 생기기 때문.

## test_results — 배열, 빈 상태로 시작

```json
"test_results": []
```

신규 파일은 항상 빈 배열로 시작한다. `untested`는 "테스트 기록이 없는 상태"일 뿐 실제 테스트 결과가
아니므로 `test_results[].status`의 허용값에서 제외한다.

**status 허용값 (확정):**
```
passed
failed
needs-review
```

테스트를 실제로 수행하면 아래처럼 항목을 추가한다:
```json
"test_results": [
  { "date": "YYYY-MM-DD", "model": "<모델명>", "status": "passed", "tested_by": "user", "notes": "..." }
]
```

## slot.version / slot.status 는 존재하지 않음

이전 초안에서 `slot.status`/`slot.version`을 검토했으나, 그 값(draft/testing/approved/deprecated/archived)은
슬롯 분류 자체가 아니라 **파일 전체의 생애주기**를 나타내므로 `management.status`/`management.version`으로
일원화했다. `slot`에는 상태/버전 필드가 없다 (`docs/SLOT_METADATA_SCHEMA.md` 참고).

## 호환성

`nodes.py`는 `positive`/`negative`/`tags`만 읽으므로(Artwork Generator는 `steps`/`cfg`/`sampler_name`/
`scheduler`를 고정 기본값으로 출력하며 개별 파일의 `settings`는 읽지 않음) `management` 추가는 기존
노드 동작에 영향 없음 (`slot` 도입 때와 동일하게 확인됨).

## 도구

- **마이그레이션**: 기존 131개 전 파일에 `management.id`를 일괄 부여 완료 (2026-07-20, 5A/5B 단계)
- **`scripts/build_registry.py`**: `management.id` 기반 정방향/역방향 의존관계 레지스트리 생성 도구.
  `dependencies` 참조 무결성 검사, `supersedes`의 역방향(`superseded_by`) 계산까지 담당. 전체 실행 시
  `scripts/registry.json`을 생성하고, 파일명/이름 일부를 인자로 주면 해당 항목의 관계만 조회 가능
  (예: `build_registry.py "이집트_신전_석양_배경"`).

## 남은 작업 (아직 미실행)

- `scripts/validate_prompts.py`에 `management.id` 형식 검사 추가 (참조 무결성은 `build_registry.py`가 이미 담당)
