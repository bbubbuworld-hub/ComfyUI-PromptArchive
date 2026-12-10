import json
import os

import comfy.samplers

NODE_DIR = os.path.dirname(os.path.realpath(__file__))
# 배포 패키징을 위해 prompts/를 이 custom node 폴더 "안"으로 이동했다(2026-12-09).
# 예전엔 ComfyUI/prompts(이 폴더 기준 2단계 위)였으나, 그러면 이 코드 폴더만 git clone한
# 다른 환경에서는 데이터를 못 찾는다. 지금처럼 NODE_DIR 바로 아래에 두면 이 폴더 하나만
# 옮겨도(git clone/zip 등) 코드+데이터가 항상 같이 움직인다.
PROMPT_ROOT = os.path.realpath(os.path.join(NODE_DIR, "prompts"))
NONE_OPTION = "선택 안 함"

DEFAULT_STEPS = 20
DEFAULT_CFG = 7.0
DEFAULT_SAMPLER = "euler"
DEFAULT_SCHEDULER = "simple"

NO_GATE_BACKGROUND_PROMPT = (
    "The camera is already positioned inside the environment. Do not create "
    "an entrance gate, overhead arch, portal, decorative border or "
    "foreground framing structure."
)

# 드롭다운에서 같은 name끼리 묶었을 때, 그 안에서 모델을 보여줄 고정 순서.
# 지금의 알파벳순 결과와 동일하도록 맞춰뒀다 — 목록에 없는 새 모델은 항상 맨 뒤로 간다.
MODEL_ORDER = [
    "Flux2-Klein",
    "GPT-Image-2",
    "Nano-Banana",
    "Qwen-Image",
    "Seedream",
    "Z-Image",
]

MODEL_ORDER_INDEX = {
    model: index for index, model in enumerate(MODEL_ORDER)
}

# Auto Resolution("2K"/"4K")의 긴 변(long side) 기준값. web/dynamic_canvas_size.js의
# calculateCanvasSize()가 Manual resolution_preset에 쓰는 "2048"/"4096"과 반드시 같은
# 값을 유지해야 한다 — Manual의 2K와 Auto의 2K가 서로 다른 픽셀 기준이 되면 안 되기
# 때문이다. Auto는 실행 시점 IMAGE tensor 비율에 의존해 JS에서는 계산할 수 없으므로,
# 동일 알고리즘(긴 변 고정 + 짧은 변 16배수 반올림)을 여기 Python으로 그대로 포팅한다.
AUTO_RESOLUTION_LONG_SIDE = {
    "2K": 2048,
    "4K": 4096,
}


def _round_to_16(value):
    return int(round(value / 16) * 16)


def _scale_to_long_side(width, height, long_side):
    """web/dynamic_canvas_size.js의 calculateCanvasSize()와 동일한 규칙.

    비율이 1:1이면 두 변 다 long_side 그대로, 아니면 긴 변=long_side,
    짧은 변=round_to_16(long_side * 작은 변 / 큰 변)."""
    if width == height:
        return long_side, long_side
    if width > height:
        return long_side, _round_to_16(long_side * height / width)
    return _round_to_16(long_side * width / height), long_side


def _ceil_to_16(value):
    """가장 가까운 16배수가 아니라, 항상 "위로" 올림한 16배수를 반환한다.

    GPT-Image-2의 gpt_image2_width/height 출력 전용 — 생성 요청 해상도가 원본보다
    작아지면 ImageCrop으로 원본 크기까지 다시 못 늘리므로(크롭은 잘라내기만 가능),
    두 축 모두 원본 이상이 되도록 독립적으로 올림한다. _round_to_16()(2K/4K Auto
    Resolution이 쓰는 가장 가까운 16배수 반올림)과는 용도가 다르므로 혼용하지 않는다."""
    return int(-(-value // 16) * 16)


# GPT-Image-2 Custom 해상도의 실제 제약 (comfy_api_nodes/nodes_openai.py의
# OpenAIGPTImage1.execute()/OpenAIGPTImageNodeV2 쪽 검증 로직과 동일한 값으로 유지).
# 이 노드는 clamp/자동 보정을 하지 않고, 위반 시 print 경고만 한다 — 조용히 다른
# 값으로 바꾸면 사용자가 왜 해상도가 달라졌는지 알 수 없기 때문이다.
GPT_IMAGE2_MAX_EDGE = 3840
GPT_IMAGE2_MAX_ASPECT_RATIO = 3.0
GPT_IMAGE2_MIN_TOTAL_PIXELS = 655_360
GPT_IMAGE2_MAX_TOTAL_PIXELS = 8_294_400


def _check_gpt_image2_limits(width, height):
    """GPT-Image-2 Custom 해상도 제약 위반 여부를 문자열 리스트로 반환 (위반 없으면 빈 리스트)."""
    violations = []
    if max(width, height) > GPT_IMAGE2_MAX_EDGE:
        violations.append(
            f"최대 변 {GPT_IMAGE2_MAX_EDGE} 초과 (현재 {max(width, height)})"
        )
    ratio = max(width, height) / min(width, height)
    if ratio > GPT_IMAGE2_MAX_ASPECT_RATIO:
        violations.append(
            f"가로:세로 비율 {GPT_IMAGE2_MAX_ASPECT_RATIO}:1 초과 (현재 {ratio:.2f}:1)"
        )
    total_pixels = width * height
    if not (GPT_IMAGE2_MIN_TOTAL_PIXELS <= total_pixels <= GPT_IMAGE2_MAX_TOTAL_PIXELS):
        violations.append(
            f"총 픽셀수 범위({GPT_IMAGE2_MIN_TOTAL_PIXELS:,}~{GPT_IMAGE2_MAX_TOTAL_PIXELS:,}) "
            f"벗어남 (현재 {total_pixels:,})"
        )
    return violations


def _scale_up_for_min_pixels(width, height, min_pixels):
    """원본 비율을 유지한 채 총 픽셀수가 min_pixels 이상이 되도록 확대한 뒤 16배수로 올림.

    gpt_image2_width/height 전용 보정 — width/height(원본 그대로) 출력이나 Manual/
    Auto Resolution 로직에는 쓰이지 않는다. 확대 비율은 반올림 전의 원본 width/height
    기준으로 계산해 비율을 최대한 정확히 보존하고, 그 결과만 _ceil_to_16으로 올림한다
    (이미 16배수로 올려둔 값을 다시 기준으로 쓰면 오차가 누적되므로 원본을 기준으로 한다).
    """
    scale = (min_pixels / (width * height)) ** 0.5
    return _ceil_to_16(width * scale), _ceil_to_16(height * scale)


def _scan_prompt_files():
    if not os.path.isdir(PROMPT_ROOT):
        return []

    files = []
    for root, _dirs, filenames in os.walk(PROMPT_ROOT):
        rel_root = os.path.relpath(root, PROMPT_ROOT)

        if rel_root.split(os.sep)[0] in ("_template", "_archived"):
            continue

        for filename in filenames:
            if not filename.lower().endswith(".json"):
                continue

            rel_path = (
                os.path.join(rel_root, filename)
                if rel_root != "."
                else filename
            )
            files.append(rel_path.replace(os.sep, "/"))

    return sorted(files)


def _category_of(rel_path):
    parts = rel_path.split("/")
    if len(parts) >= 2:
        return parts[-2]
    return None


def _scan_category_files(category):
    return [f for f in _scan_prompt_files() if _category_of(f) == category]


def _folder_signature(category):
    signature = []
    for rel_path in _scan_category_files(category):
        full_path = os.path.join(PROMPT_ROOT, *rel_path.split("/"))
        try:
            stat = os.stat(full_path)
            signature.append((rel_path, stat.st_mtime, stat.st_size))
        except OSError:
            continue
    return tuple(signature)


def _read_json(rel_path):
    if not rel_path:
        return None

    path = os.path.join(PROMPT_ROOT, *rel_path.split("/"))
    if not os.path.isfile(path):
        return None

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


_display_cache = {}


def _model_sort_index(model):
    return MODEL_ORDER_INDEX.get(model, len(MODEL_ORDER))


def _display_entry_sort_key(entry):
    name, model, _rel_path = entry
    return (name, _model_sort_index(model), model)


def _display_name_map(category):
    signature = _folder_signature(category)
    cached = _display_cache.get(category)
    if cached and cached[0] == signature:
        return cached[1]

    entries = []
    for rel_path in _scan_category_files(category):
        data = _read_json(rel_path) or {}
        model = rel_path.split("/")[0]
        name = data.get("name") or rel_path
        entries.append((name, model, rel_path))

    # 같은 name끼리 묶어서 보여주기 위해 정렬한다 — 모델별 폴더 경로 알파벳순
    # (기존 _scan_category_files 순서)이 아니라 "같은 항목이 모델별로 나열되는" 순서.
    entries.sort(key=_display_entry_sort_key)

    mapping = {}
    counts = {}
    for name, model, rel_path in entries:
        base_display = f"{name} [{model}]"
        counts[base_display] = counts.get(base_display, 0) + 1
        display = (
            base_display
            if counts[base_display] == 1
            else f"{base_display} ({counts[base_display]})"
        )
        mapping[display] = rel_path

    _display_cache[category] = (signature, mapping)
    return mapping


def _join(*parts):
    return ", ".join(part for part in parts if part)


def _strip_backdrop_phrases(theme_data, remove_phrases):
    phrases = remove_phrases or []
    positive = theme_data.get("positive", "")
    if not phrases:
        return positive
    parts = [p.strip() for p in positive.split(",")]
    parts = [p for p in parts if p not in phrases]
    parts = [p for p in parts if p]
    return ", ".join(parts)


class PromptArchiveBase:
    """카테고리별 프롬프트 JSON을 선택하고 자동으로 합쳐 불러오는 노드."""

    CATEGORY = "bbubbu/Prompt Archive"

    RETURN_TYPES = (
        "STRING",
        "STRING",
        "STRING",
        "INT",
        "FLOAT",
        comfy.samplers.KSampler.SAMPLERS,
        comfy.samplers.KSampler.SCHEDULERS,
    )

    RETURN_NAMES = (
        "positive",
        "negative",
        "tags",
        "steps",
        "cfg",
        "sampler_name",
        "scheduler",
    )

    FUNCTION = "load"

    INPUT_DEFINITIONS = []
    MERGE_ORDER = []

    @classmethod
    def INPUT_TYPES(cls):
        optional = {}
        for definition in cls.INPUT_DEFINITIONS:
            mapping = _display_name_map(definition["subpath"])
            options = [NONE_OPTION] + list(mapping.keys())
            optional[definition["key"]] = (options,)

        return {
            "required": {},
            "optional": optional,
        }

    def _resolve(self, key, value):
        for definition in self.INPUT_DEFINITIONS:
            if definition["key"] == key:
                mapping = _display_name_map(definition["subpath"])
                rel_path = mapping.get(value)
                return _read_json(rel_path) or {}
        return {}

    def _merge_tags(self, resolved):
        tag_list = []
        for data in resolved.values():
            for tag in data.get("tags", []):
                if tag not in tag_list:
                    tag_list.append(tag)
        return ", ".join(tag_list)

    def _resolve_settings(self, main_data):
        settings = main_data.get("settings") or {}
        steps = settings.get("steps", DEFAULT_STEPS)
        cfg = settings.get("cfg", DEFAULT_CFG)
        sampler_name = settings.get("sampler_name", DEFAULT_SAMPLER)
        scheduler = settings.get("scheduler", DEFAULT_SCHEDULER)

        if sampler_name not in comfy.samplers.KSampler.SAMPLERS:
            sampler_name = DEFAULT_SAMPLER

        if scheduler not in comfy.samplers.KSampler.SCHEDULERS:
            scheduler = DEFAULT_SCHEDULER

        return steps, cfg, sampler_name, scheduler

    def load(self, **kwargs):
        resolved = {key: self._resolve(key, value) for key, value in kwargs.items()}

        positive = _join(
            *[resolved.get(key, {}).get("positive", "") for key in self.MERGE_ORDER]
        )

        main_data = resolved.get("main", {})
        negative_data = resolved.get("negative", {})
        negative = _join(
            main_data.get("negative", ""),
            negative_data.get("negative", ""),
        )

        tags = self._merge_tags(resolved)
        steps, cfg, sampler_name, scheduler = self._resolve_settings(main_data)

        return (
            positive,
            negative,
            tags,
            steps,
            cfg,
            sampler_name,
            scheduler,
        )


class BbubbuPromptArchiveArtworkGenerator(PromptArchiveBase):
    """subject 직접 입력 기반 PromptArchive의 유일한 기반 노드.

    subject는 유일한 핵심 대상이자 필수 입력이다.
    theme, asset_type, role, material, composition, style, lighting,
    camera, quality는 subject에 추가되는 modifier이며 positive에 병합된다.

    생성 설정(steps, cfg, sampler, scheduler)은 현재 이 노드의 고정 기본값을 사용하며,
    추후 model_profile 등의 별도 카테고리로 분리할 수 있다.

    character, background, misc 카테고리를 사용하던 기존 노드는 삭제되었으며,
    이 Artwork Generator가 PromptArchive의 유일한 기반 노드다.
    앞으로 신규 modifier와 카테고리는 INPUT_DEFINITIONS 확장으로 추가한다.

    preset 기능은 다른 modifier와의 중복을 방지하기 위해 제거했으며,
    필요할 경우 별도 설계로 재도입한다.

    canvas_width/canvas_height는 실제 downstream 이미지 생성 노드(예: GPT-Image-2의
    custom_width/custom_height, Seedream/Flux2-Klein/Qwen-Image 등 로컬 계열 width/height)에
    연결하기 위한 순수 픽셀 값 출력이며, positive/tags에는 반영하지 않는다 (해상도 제어와
    프롬프트 내용을 분리). Nano Banana(Gemini)는 raw width/height 입력 자체가 없고
    aspect_ratio 문자열만 받으므로 이 출력을 직접 연결할 수 없고, GPT-Image-1/1.5는 size
    프리셋 문자열 방식이라 마찬가지로 직접 연결이 불가하다 — 이는 각 downstream 노드의
    구조적 제약이며 이 노드가 대신 강제하지 않는다. resolution_preset의 "4096"도 같은
    이유로 문서화만 한다: GPT-Image-2는 한 변 최대 3840 제한이 있어 4096 프리셋은 그
    모델에서는 사용할 수 없지만, 로컬 계열 등 다른 downstream에서는 유효하므로 이 노드가
    모델별 상한을 강제로 검증하지 않는다.

    resolution_mode="Auto from Image"이고 image 입력이 연결된 경우, canvas_width/
    canvas_height 파라미터 값은 무시되고 image tensor의 실제 width/height로 대체된다.
    image가 연결되지 않은 경우(resolution_mode와 무관하게 image 자체가 선택 안 된 경우
    포함) 에러 없이 기존 canvas_width/canvas_height(Manual 값)를 그대로 사용한다 —
    즉 이 노드는 항상 Manual 값을 기본/fallback으로 두고, Auto 조건이 전부 충족될 때만
    override한다. image는 Load Image 등 IMAGE를 출력하는 어떤 노드에도 연결 가능한
    일반 IMAGE 소켓이며, 특정 노드에 종속되지 않는다.

    gpt_image2_width/gpt_image2_height는 width/height(위 Manual/Auto 로직으로 이미
    결정된 최종값)를 가로/세로 독립적으로 16배수 "올림"(_ceil_to_16)한 추가 출력이다.
    GPT-Image-2의 Custom 해상도가 16배수를 요구하기 때문에 존재하며, width/height
    자체는 전혀 바꾸지 않는다(다른 모델은 지금처럼 width/height만 쓰면 되고 영향 없음).
    올림이라 결과가 항상 원본 이상이므로, GPT-Image-2로 생성 후 ImageCrop 등으로
    width/height(원본 그대로) 크기로 다시 잘라낼 수 있다 — 반대로 가장 가까운 값으로
    반올림하면 한쪽이 원본보다 작아질 수 있어 크롭으로 복원이 불가능해진다. 최대 변/
    비율/총 픽셀수 등 GPT-Image-2의 나머지 Custom 제약은 조용히 보정하지 않고,
    위반 시 print 경고만 한다(_check_gpt_image2_limits).
    """

    # PromptArchiveBase의 7개 출력(positive~scheduler)은 그대로 유지하고 width/height를
    # 8, 9번째 출력으로 맨 뒤에 추가한다. base 클래스 자체는 건드리지 않는다.
    # gpt_image2_width/gpt_image2_height는 10, 11번째로 추가 — 기존 width/height(8, 9번째)
    # 출력 슬롯 인덱스는 그대로 유지되므로 기존 워크플로의 출력 연결에는 영향이 없다.
    RETURN_TYPES = PromptArchiveBase.RETURN_TYPES + ("INT", "INT", "INT", "INT")
    RETURN_NAMES = PromptArchiveBase.RETURN_NAMES + (
        "width", "height", "gpt_image2_width", "gpt_image2_height",
    )

    # 항상 이 값을 사용한다. 모델별 생성 설정이 필요해지면 별도 카테고리(model_profile/
    # generation_profile)로 분리할 것.
    DEFAULT_SETTINGS_PROFILE = {
        "steps": 30,
        "cfg": 3.5,
        "sampler_name": "euler",
        "scheduler": "simple",
    }

    INPUT_DEFINITIONS = [
        {"key": "theme", "subpath": "theme", "label": "테마"},
        {"key": "sub_theme", "subpath": "sub_theme", "label": "서브 테마"},
        {"key": "asset_type", "subpath": "asset_type", "label": "에셋 유형"},
        {"key": "role", "subpath": "role", "label": "역할"},
        {"key": "material", "subpath": "material", "label": "재질"},
        {"key": "composition", "subpath": "composition", "label": "구도"},
        {"key": "style", "subpath": "style", "label": "아트 스타일"},
        {"key": "lighting", "subpath": "lighting", "label": "조명"},
        {"key": "camera", "subpath": "camera", "label": "시점"},
        {"key": "quality", "subpath": "quality", "label": "품질"},
        {"key": "negative", "subpath": "negative", "label": "제외 요소"},
    ]

    MERGE_ORDER = [
        "theme", "sub_theme", "asset_type", "role", "material",
        "composition", "style", "lighting", "camera", "quality",
    ]

    @classmethod
    def INPUT_TYPES(cls):
        input_types = super().INPUT_TYPES()
        input_types["required"] = {
            "subject": ("STRING", {"multiline": True, "default": ""}),
        }

        # negative는 INPUT_DEFINITIONS 기반 병합 로직(_resolve)이 그대로 참조하므로
        # 목록/순서는 안 건드리고, 화면 표시 순서만 quality 다음에 aspect_ratio ->
        # resolution_preset -> canvas_width/height가 오도록 negative를 잠깐 꺼냈다가
        # 마지막에 다시 넣는다.
        optional = input_types["optional"]
        negative_option = optional.pop("negative", None)
        # aspect_ratio/resolution_preset은 canvas_width/height 값을 채워주는 JS 보조
        # 위젯일 뿐이며 load()에서 계산에 쓰이지 않는다 (실시간 자동 계산은
        # web/dynamic_canvas_size.js가 담당 — Python INPUT_TYPES는 위젯 등록 시점에만
        # 호출되어 실시간 갱신을 할 수 없다).
        optional["aspect_ratio"] = (
            [
                "Custom", "1:1", "16:9", "9:16", "4:3", "3:4",
                "3:2", "2:3", "4:5", "5:4", "21:9",
            ],
            {"default": "Custom"},
        )
        optional["resolution_preset"] = (
            ["Custom", "1024", "1536", "2048", "3072", "4096"],
            {"default": "Custom"},
        )
        optional["canvas_width"] = (
            "INT",
            {"default": 1024, "min": 256, "max": 8192, "step": 16},
        )
        optional["canvas_height"] = (
            "INT",
            {"default": 1024, "min": 256, "max": 8192, "step": 16},
        )
        if negative_option is not None:
            optional["negative"] = negative_option

        # 중요(위젯 순서 고정): ComfyUI 프론트엔드는 저장된 워크플로의 widgets_values를
        # 위젯 "이름"이 아니라 "배열 인덱스"로 그대로 복원한다
        # (widgets[i].value = widgets_values[i]). Auto Resolution 도입 이전에 저장된
        # 워크플로는 여기까지(theme...quality, aspect_ratio, resolution_preset,
        # canvas_width, canvas_height, negative)만 widgets_values에 들어있다. 따라서
        # resolution_mode/auto_resolution은 반드시 이 전부(negative 포함)보다 "뒤"에만
        # 추가해야 한다 — 중간에 끼워 넣으면 그 뒤 위젯 전부가 한 칸씩 밀려 옛 값이
        # 엉뚱한 위젯에 들어간다(실제로 한 번 발생해 aspect_ratio/resolution_preset/
        # canvas_height 검증 오류로 재현됨). 이렇게 맨 끝에 추가하면 옛 workflow의
        # (더 짧은) widgets_values 배열이 여기까지 도달하지 않으므로 클래스 기본값
        # ("Manual"/"Original")으로 안전하게 채워진다.
        optional["resolution_mode"] = (
            ["Manual", "Auto from Image"],
            {"default": "Manual"},
        )
        # Auto from Image 전용 해상도 선택. Original은 image의 실제 width/height를
        # 그대로 쓰고, 2K/4K는 AUTO_RESOLUTION_LONG_SIDE 기준으로 비율을 유지한 채
        # 스케일한다 (Manual의 resolution_preset "2048"/"4096"과 동일 기준).
        optional["auto_resolution"] = (
            ["Original", "2K", "4K"],
            {"default": "Original"},
        )
        # Auto from Image 모드에서 쓰는 일반 IMAGE 소켓. Load Image에 한정되지 않고
        # IMAGE를 출력하는 임의의 노드를 연결할 수 있다. 연결 안 하면 load()에 이
        # 키워드 인자 자체가 전달되지 않으므로 기본값 None으로 받는다. 소켓이라
        # widgets_values 배열에는 포함되지 않으므로 위젯 인덱스에 영향을 주지 않는다.
        optional["image"] = ("IMAGE", {})

        return input_types

    def load(
        self,
        subject="",
        resolution_mode="Manual",
        aspect_ratio="Custom",
        resolution_preset="Custom",
        canvas_width=1024,
        canvas_height=1024,
        image=None,
        auto_resolution="Original",
        **kwargs,
    ):
        subject = (subject or "").strip()
        if not subject:
            raise ValueError("bbubbu Prompt Archive - Artwork Generator: subject를 입력해야 합니다.")

        resolved = {key: self._resolve(key, value) for key, value in kwargs.items()}

        theme_family = resolved.get("theme", {}).get("slot", {}).get("theme_family")
        sub_theme_data = resolved.get("sub_theme", {})
        sub_theme_family = sub_theme_data.get("slot", {}).get("theme_family")
        if sub_theme_data and sub_theme_family != theme_family:
            print(
                "[PromptArchive] Invalid sub-theme for selected theme.\n"
                "Sub-theme has been ignored."
            )
            resolved["sub_theme"] = {}

        # 무효화(theme_family 불일치)된 경우 위에서 resolved["sub_theme"]가 이미 {}로
        # 리셋되어 있으므로 여기서 다시 읽는다 — 리셋 이전의 sub_theme_data를 그대로
        # 쓰면 무효화된 sub_theme까지 이 조건을 통과할 수 있어 안전하지 않다.
        sub_theme_data = resolved.get("sub_theme", {})
        theme_data = dict(resolved.get("theme", {}))
        # Theme.backdrop_phrases는 "제거 가능한 후보 전체(allow-list)"이고
        # SubTheme.suppress_parent_backdrop_phrases는 "그중 실제로 제거할 부분집합"이다.
        # sub_theme이 backdrop_phrases에 없는 문자열(예: theme identity/palette 문구)을
        # 요청해도, 교집합을 취하지 않으면 그 문구까지 제거될 수 있어 반드시 필터링한다.
        allowed_phrases = theme_data.get("backdrop_phrases") or []
        requested_phrases = sub_theme_data.get("slot", {}).get("suppress_parent_backdrop_phrases") or []
        effective_remove_phrases = [p for p in requested_phrases if p in allowed_phrases]
        if effective_remove_phrases:
            theme_data["positive"] = _strip_backdrop_phrases(theme_data, effective_remove_phrases)
            resolved["theme"] = theme_data

        positive_parts = [subject] + [
            resolved.get(key, {}).get("positive", "") for key in self.MERGE_ORDER
        ]

        asset_role = resolved.get("asset_type", {}).get("slot", {}).get("asset_role")
        gate_allowed = resolved.get("sub_theme", {}).get("slot", {}).get("gate_allowed", False)
        if asset_role == "background" and not gate_allowed:
            positive_parts.append(NO_GATE_BACKGROUND_PROMPT)

        positive = _join(*positive_parts)

        negative_data = resolved.get("negative", {})
        negative = negative_data.get("negative", "")

        tags = self._merge_tags(resolved)

        profile = self.DEFAULT_SETTINGS_PROFILE
        steps = profile["steps"]
        cfg = profile["cfg"]
        sampler_name = profile["sampler_name"]
        scheduler = profile["scheduler"]

        if resolution_mode == "Auto from Image":
            if auto_resolution != "Original" and auto_resolution not in AUTO_RESOLUTION_LONG_SIDE:
                print(
                    f"[PromptArchive] 알 수 없는 auto_resolution 값 '{auto_resolution}'. "
                    "Original로 대체합니다."
                )
                auto_resolution = "Original"

            if image is not None:
                raw_height = int(image.shape[1])
                raw_width = int(image.shape[2])
                if auto_resolution == "Original":
                    canvas_width, canvas_height = raw_width, raw_height
                else:
                    long_side = AUTO_RESOLUTION_LONG_SIDE[auto_resolution]
                    canvas_width, canvas_height = _scale_to_long_side(raw_width, raw_height, long_side)
            else:
                print(
                    "[PromptArchive] Auto from Image가 선택되었지만 image 입력이 "
                    "연결되지 않았습니다. canvas_width/canvas_height(Manual 값)를 "
                    "그대로 사용합니다."
                )

        gpt_image2_width = _ceil_to_16(canvas_width)
        gpt_image2_height = _ceil_to_16(canvas_height)
        if gpt_image2_width * gpt_image2_height < GPT_IMAGE2_MIN_TOTAL_PIXELS:
            gpt_image2_width, gpt_image2_height = _scale_up_for_min_pixels(
                canvas_width, canvas_height, GPT_IMAGE2_MIN_TOTAL_PIXELS
            )
        gpt2_violations = _check_gpt_image2_limits(gpt_image2_width, gpt_image2_height)
        if gpt2_violations:
            print(
                "[PromptArchive] gpt_image2_width/height"
                f"({gpt_image2_width}x{gpt_image2_height})가 GPT-Image-2 Custom 해상도 "
                f"제한을 벗어났습니다: {'; '.join(gpt2_violations)}. GPT-Image-2 노드에서 "
                "오류가 발생할 수 있습니다."
            )

        return (
            positive, negative, tags, steps, cfg, sampler_name, scheduler,
            canvas_width, canvas_height, gpt_image2_width, gpt_image2_height,
        )


class BbubbuPromptArchiveLightingBuilder(PromptArchiveBase):
    """슬롯게임 아트 전용 라이팅 프롬프트 조각 Builder.

    캐릭터/아이템/심볼 등에 적용할 라이팅 문구(주광/색/보조광/방향/강도/반사광/블룸)만 조합해
    출력하는 독립 보조 노드. 테마/구도/카메라/화풍/품질/캐릭터-아이템 정체성은 포함하지 않는다.
    이 노드는 생성 설정을 결정하지 않으므로 steps/cfg/sampler/scheduler는 출력하지 않는다
    (RETURN_TYPES/RETURN_NAMES를 base와 다르게 오버라이드 — 다른 PromptArchive 노드에는 영향 없음).
    primary_color/secondary_color는 동일한 lighting_color 폴더를 공유 참조한다(로더가 입력 키 단위로
    subpath를 조회하므로 두 입력이 같은 카테고리 폴더를 안전하게 공유 가능).
    """

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("positive", "tags")

    INPUT_DEFINITIONS = [
        {"key": "light_type", "subpath": "lighting_type", "label": "주광 방식"},
        {"key": "primary_color", "subpath": "lighting_color", "label": "주광 색상"},
        {"key": "secondary_light", "subpath": "lighting_secondary", "label": "보조광 방식"},
        {"key": "secondary_color", "subpath": "lighting_color", "label": "보조광 색상"},
        {"key": "direction", "subpath": "lighting_direction", "label": "방향"},
        {"key": "intensity", "subpath": "lighting_intensity", "label": "강도"},
        {"key": "reflection", "subpath": "lighting_reflection", "label": "반사광"},
        {"key": "bloom", "subpath": "lighting_bloom", "label": "블룸"},
    ]

    MERGE_ORDER = [
        "light_type", "primary_color", "secondary_light", "secondary_color",
        "direction", "intensity", "reflection", "bloom",
    ]

    @classmethod
    def INPUT_TYPES(cls):
        input_types = super().INPUT_TYPES()
        input_types["optional"]["custom_lighting"] = (
            "STRING", {"multiline": True, "default": ""},
        )
        return input_types

    def load(self, custom_lighting="", **kwargs):
        resolved = {key: self._resolve(key, value) for key, value in kwargs.items()}

        positive = _join(
            *[resolved.get(key, {}).get("positive", "") for key in self.MERGE_ORDER],
            (custom_lighting or "").strip(),
        )

        tags = self._merge_tags(resolved)

        return (positive, tags)


NODE_CLASS_MAPPINGS = {
    "bbubbuPromptArchiveArtworkGenerator": BbubbuPromptArchiveArtworkGenerator,
    "bbubbuPromptArchiveLightingBuilder": BbubbuPromptArchiveLightingBuilder,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "bbubbuPromptArchiveArtworkGenerator": "bbubbu Prompt Archive - Artwork Generator",
    "bbubbuPromptArchiveLightingBuilder": "bbubbu Prompt Archive - Lighting Builder",
}


def _sub_themes_for_theme(theme_display):
    theme_map = _display_name_map("theme")
    theme_rel_path = theme_map.get(theme_display)
    theme_data = _read_json(theme_rel_path) or {}
    theme_family = theme_data.get("slot", {}).get("theme_family")

    options = [NONE_OPTION]
    if theme_family:
        for display, rel_path in _display_name_map("sub_theme").items():
            data = _read_json(rel_path) or {}
            if data.get("slot", {}).get("theme_family") == theme_family:
                options.append(display)
    return options


try:
    from server import PromptServer
    from aiohttp import web as _aiohttp_web

    @PromptServer.instance.routes.get("/promptarchive/sub_themes")
    async def _promptarchive_sub_themes(request):
        theme_display = request.query.get("theme", "")
        options = _sub_themes_for_theme(theme_display)
        return _aiohttp_web.json_response({"sub_themes": options})
except Exception as _route_error:
    print(f"[PromptArchive] sub_theme API 라우트 등록 건너뜀 (독립 실행 환경 등): {_route_error}")
