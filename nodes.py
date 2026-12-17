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


# body_type의 "글래머러스 체형 (Glamorous Figure)"를 "볼륨감 있는 체형 (Curvy Figure)"로
# 표시 이름만 변경(2026-12-15)하면서, 그 이전에 저장된 워크플로우의 body_type 위젯에는
# 여전히 구 표시 문자열이 저장되어 있다. _display_name_map()은 현재 name 필드 기준으로만
# 매핑을 만들기 때문에 구 문자열은 더 이상 그 안에 없다 — _resolve()에서 이 별칭 테이블로
# 한 번 더 찾아 같은 파일(glamorous_figure.json)로 연결해 기존 선택값이 계속 정상 동작하게
# 한다. positive/negative 등 실제 프롬프트 내용은 전혀 바뀌지 않았으므로 결과도 동일하다.
_LEGACY_DISPLAY_ALIASES = {
    "글래머러스 체형 (Glamorous Figure) [공용]": "공용/body_type/glamorous_figure.json",
}


def _join(*parts):
    return ", ".join(part for part in parts if part)


def _strip_phrases(data, remove_phrases):
    """data["positive"]에서 remove_phrases에 있는 콤마 구절만 제거한다.

    원래는 Theme/SubTheme 배경 문구 제거 전용(_strip_backdrop_phrases)이었으나, Camera Angle/
    Shot Distance/Gaze Direction 신규 체계(2026-12-11) 도입으로 asset_type의 기본 시선 문구,
    기존 camera의 각도/거리/시선 구절 제거에도 동일하게 재사용하면서 이름을 범용화했다.
    """
    phrases = remove_phrases or []
    positive = data.get("positive", "")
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
                rel_path = mapping.get(value) or _LEGACY_DISPLAY_ALIASES.get(value)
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
    """

    # PromptArchiveBase의 7개 출력(positive~scheduler)은 그대로 유지하고 width/height를
    # 8, 9번째 출력으로 맨 뒤에 추가한다. base 클래스 자체는 건드리지 않는다.
    # reference_image(10번째)도 같은 방식으로 맨 뒤에 추가한다 — image 입력으로 들어온
    # IMAGE 텐서를 가공 없이 그대로 돌려주는 패스스루 출력. 기존 9개 출력의 순서/타입은
    # 변경하지 않으므로 이 출력을 쓰지 않는 기존 워크플로는 영향받지 않는다.
    RETURN_TYPES = PromptArchiveBase.RETURN_TYPES + ("INT", "INT", "IMAGE")
    RETURN_NAMES = PromptArchiveBase.RETURN_NAMES + ("width", "height", "reference_image")
    OUTPUT_TOOLTIPS = (
        "병합된 positive 프롬프트.",
        "병합된 negative 프롬프트.",
        "병합에 쓰인 태그 목록.",
        "권장 steps.",
        "권장 cfg.",
        "권장 sampler_name.",
        "권장 scheduler.",
        "캔버스 가로 픽셀 값(Manual 또는 Auto from Image 기준).",
        "캔버스 세로 픽셀 값(Manual 또는 Auto from Image 기준).",
        "image 입력으로 들어온 IMAGE 텐서를 가공 없이 그대로 전달하는 패스스루 출력. "
        "image가 연결되지 않았으면 None이 전달되며, downstream 노드가 이를 미연결과 "
        "동일하게 처리하는지는 해당 노드 쪽 구현에 따른다.",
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
        # 2026-12-11: Camera Angle/Shot Distance/Gaze Direction 신규 체계. 위젯 등록 순서는
        # INPUT_TYPES()에서 별도로 맨 끝에 배치하므로(기존 workflow 호환성), 이 리스트 안의
        # 위치는 위젯 순서에 영향을 주지 않는다 — _resolve()의 선형 탐색에만 쓰인다.
        {"key": "camera_angle", "subpath": "camera_angle", "label": "카메라 각도"},
        {"key": "shot_distance", "subpath": "shot_distance", "label": "촬영 거리"},
        {"key": "gaze_direction", "subpath": "gaze_direction", "label": "시선 방향"},
        # 2026-12-14: Body Type(체형) 신규 축. 위젯 등록 순서는 INPUT_TYPES()에서 기존
        # camera_angle/shot_distance/gaze_direction과 같은 방식으로 맨 끝에 배치한다
        # (이 리스트 안의 위치는 위젯 순서에 영향을 주지 않고 _resolve()의 선형 탐색에만 쓰임).
        {"key": "body_type", "subpath": "body_type", "label": "체형"},
    ]

    MERGE_ORDER = [
        "theme", "sub_theme", "asset_type", "role", "body_type", "material",
        "composition", "style", "lighting", "camera",
        "camera_angle", "shot_distance", "gaze_direction",
        "quality",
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
        # 2026-12-11: camera_angle/shot_distance/gaze_direction도 negative와 동일하게 미리
        # 꺼내뒀다가 맨 끝(auto_resolution 다음, image 소켓 전)에 다시 넣는다 — 그래야 기존
        # workflow의 widgets_values 길이보다 항상 뒤에 위치해 인덱스가 밀리지 않는다.
        camera_angle_option = optional.pop("camera_angle", None)
        shot_distance_option = optional.pop("shot_distance", None)
        gaze_direction_option = optional.pop("gaze_direction", None)
        # 2026-12-14: body_type도 동일한 이유로 미리 꺼내뒀다가 camera_angle/shot_distance/
        # gaze_direction 다음, image 소켓 전에 다시 넣는다 — 기존 workflow의 widgets_values
        # 길이보다 항상 뒤에 위치시켜 인덱스가 밀리지 않게 하기 위함.
        body_type_option = optional.pop("body_type", None)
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
        # 신규 3종: 기존 workflow가 저장한 widgets_values보다 항상 뒤에 위치해야 안전하므로
        # image 소켓 바로 앞, 지금까지 등록된 모든 위젯보다 뒤에 추가한다.
        if camera_angle_option is not None:
            optional["camera_angle"] = camera_angle_option
        if shot_distance_option is not None:
            optional["shot_distance"] = shot_distance_option
        if gaze_direction_option is not None:
            optional["gaze_direction"] = gaze_direction_option
        if body_type_option is not None:
            optional["body_type"] = body_type_option

        optional["image"] = ("IMAGE", {
            "tooltip": (
                "두 가지 용도로 쓰인다: (1) resolution_mode가 'Auto from Image'일 때 이 "
                "이미지의 width/height로 canvas_width/canvas_height를 계산한다. "
                "(2) 연결된 이미지는 reference_image 출력으로 가공 없이 그대로 전달되므로, "
                "GPT Image 등 이미지 편집을 지원하는 downstream 노드의 참조 이미지 입력에 "
                "연결할 수 있다. 이 노드 자신은 이미지 내용을 해석하지 않는다."
            ),
        })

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

        # ----------------------------------------------------------------
        # 2026-12-11: Camera Angle / Shot Distance / Gaze Direction 신규 체계.
        # 기존 camera(각도+거리+일부 시선 결합형) 13종은 그대로 보존하고, 신규 3개 축과
        # 겹치는 phrase만 선택적으로 제거한다(전체 무시 아님) — 신규 축 중 선택 안 한
        # 것이 있으면 기존 camera의 그 부분 정보는 그대로 살아남는다.
        # ----------------------------------------------------------------
        new_angle_selected = bool(resolved.get("camera_angle", {}).get("positive"))
        new_distance_selected = bool(resolved.get("shot_distance", {}).get("positive"))
        new_gaze_selected = bool(resolved.get("gaze_direction", {}).get("positive"))

        camera_data = resolved.get("camera", {})
        if camera_data:
            remove_list = []
            if new_angle_selected:
                remove_list += camera_data.get("angle_phrases", [])
            if new_distance_selected:
                remove_list += camera_data.get("distance_phrases", [])
            if new_gaze_selected:
                remove_list += camera_data.get("gaze_phrases", [])
            if remove_list:
                camera_data = dict(camera_data)
                camera_data["positive"] = _strip_phrases(camera_data, remove_list)
                resolved["camera"] = camera_data

        # "완전 후면"처럼 얼굴 자체가 보이지 않는 각도 + "카메라 응시"의 물리적 모순 처리.
        # 최종 유효 각도는 camera_angle이 선택되어 있으면 그걸 기준으로, 아니면 기존 camera를
        # 기준으로 판정한다(레거시 camera에 남은 blocks_camera_gaze가 신규 camera_angle 선택을
        # 무시하고 잘못 충돌 판정하는 것을 방지).
        # 신규 체계(camera_angle 또는 gaze_direction)를 전혀 안 쓰는 완전 레거시 워크플로우는
        # 이 블록 자체를 건너뛰어 기존 출력(이미 존재하던 완전 후면+asset_type 기본 시선 간
        # 잠재적 충돌 포함)을 그대로 보존한다 — 이 문제는 신규 체계 사용 시에만 해결한다.
        if new_angle_selected or new_gaze_selected:
            effective_angle_data = resolved.get("camera_angle", {}) if new_angle_selected else resolved.get("camera", {})
            facing_away_conflict = bool(effective_angle_data.get("blocks_camera_gaze"))

            if facing_away_conflict:
                gaze_data = resolved.get("gaze_direction", {})
                removed_something = False

                if gaze_data.get("implies_camera_contact"):
                    resolved["gaze_direction"] = {}
                    new_gaze_selected = False
                    removed_something = True

                asset_type_data = dict(resolved.get("asset_type", {}))
                default_gaze_phrases = asset_type_data.get("gaze_phrases") or []
                if default_gaze_phrases:
                    stripped = _strip_phrases(asset_type_data, default_gaze_phrases)
                    if stripped != asset_type_data.get("positive"):
                        asset_type_data["positive"] = stripped
                        resolved["asset_type"] = asset_type_data
                        removed_something = True

                if removed_something:
                    print(
                        "[PromptArchive] 완전 후면(Back View) 각도에서는 얼굴이 보이지 않아 "
                        "'카메라 응시' 시선 지시를 제외했습니다. 카메라 각도가 우선 적용됩니다."
                    )

        # 신규 gaze_direction을 선택한 경우, asset_type의 기본 시선 문구("making direct eye
        # contact with the viewer")가 함께 남아 서로 다른 방향의 시선이 동시에 들어가는 것을
        # 막는다. gaze_direction을 선택 안 함으로 두면(옛 workflow 포함) 전혀 영향 없음.
        if new_gaze_selected:
            asset_type_data = dict(resolved.get("asset_type", {}))
            gaze_phrases = asset_type_data.get("gaze_phrases") or []
            if gaze_phrases:
                stripped = _strip_phrases(asset_type_data, gaze_phrases)
                if stripped != asset_type_data.get("positive"):
                    asset_type_data["positive"] = stripped
                    resolved["asset_type"] = asset_type_data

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
            theme_data["positive"] = _strip_phrases(theme_data, effective_remove_phrases)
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

        return (
            positive, negative, tags, steps, cfg, sampler_name, scheduler,
            canvas_width, canvas_height, image,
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
