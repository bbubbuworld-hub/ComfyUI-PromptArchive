import json
import os

import comfy.samplers

NODE_DIR = os.path.dirname(os.path.realpath(__file__))
PROMPT_ROOT = os.path.realpath(os.path.join(NODE_DIR, "..", "..", "prompts"))
NONE_OPTION = "선택 안 함"

DEFAULT_STEPS = 20
DEFAULT_CFG = 7.0
DEFAULT_SAMPLER = "euler"
DEFAULT_SCHEDULER = "simple"


def _scan_prompt_files():
    if not os.path.isdir(PROMPT_ROOT):
        return []

    files = []
    for root, _dirs, filenames in os.walk(PROMPT_ROOT):
        rel_root = os.path.relpath(root, PROMPT_ROOT)

        if rel_root.split(os.sep)[0] == "_template":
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


def _display_name_map(category):
    signature = _folder_signature(category)
    cached = _display_cache.get(category)
    if cached and cached[0] == signature:
        return cached[1]

    mapping = {}
    counts = {}
    for rel_path in _scan_category_files(category):
        data = _read_json(rel_path) or {}
        model = rel_path.split("/")[0]
        name = data.get("name") or rel_path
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


class PromptArchiveBase:
    CATEGORY = "prompt_archive_v4"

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


class PromptArchiveCharacter(PromptArchiveBase):
    WORK_TYPE = "character"

    INPUT_DEFINITIONS = [
        {"key": "main", "subpath": "character_main", "label": "기본 프롬프트"},
        {"key": "character", "subpath": "character", "label": "캐릭터 특징"},
        {"key": "theme", "subpath": "theme", "label": "테마"},
        {"key": "style", "subpath": "style", "label": "아트 스타일"},
        {"key": "quality", "subpath": "quality", "label": "품질"},
        {"key": "lighting", "subpath": "lighting", "label": "조명"},
        {"key": "camera", "subpath": "camera", "label": "시점"},
        {"key": "composition", "subpath": "character_composition", "label": "구도"},
        {"key": "negative", "subpath": "negative", "label": "제외 요소"},
    ]

    MERGE_ORDER = [
        "main", "character", "theme", "style",
        "quality", "lighting", "camera", "composition",
    ]


class PromptArchiveBackground(PromptArchiveBase):
    WORK_TYPE = "background"

    INPUT_DEFINITIONS = [
        {"key": "main", "subpath": "background_main", "label": "기본 프롬프트"},
        {"key": "theme", "subpath": "theme", "label": "테마"},
        {"key": "environment", "subpath": "environment", "label": "환경"},
        {"key": "architecture", "subpath": "architecture", "label": "건축"},
        {"key": "style", "subpath": "style", "label": "아트 스타일"},
        {"key": "quality", "subpath": "quality", "label": "품질"},
        {"key": "lighting", "subpath": "lighting", "label": "조명"},
        {"key": "camera", "subpath": "camera", "label": "시점"},
        {"key": "composition", "subpath": "background_composition", "label": "구도"},
        {"key": "negative", "subpath": "negative", "label": "제외 요소"},
    ]

    MERGE_ORDER = [
        "main", "theme", "environment", "architecture",
        "style", "quality", "lighting", "camera", "composition",
    ]


class PromptArchiveItem(PromptArchiveBase):
    WORK_TYPE = "item"

    INPUT_DEFINITIONS = [
        {"key": "main", "subpath": "item_main", "label": "기본 프롬프트"},
        {"key": "item_type", "subpath": "item_type", "label": "아이템 종류"},
        {"key": "theme", "subpath": "theme", "label": "테마"},
        {"key": "material", "subpath": "material", "label": "재질"},
        {"key": "style", "subpath": "style", "label": "아트 스타일"},
        {"key": "quality", "subpath": "quality", "label": "품질"},
        {"key": "lighting", "subpath": "lighting", "label": "조명"},
        {"key": "camera", "subpath": "camera", "label": "시점"},
        {"key": "composition", "subpath": "item_composition", "label": "구도"},
        {"key": "negative", "subpath": "negative", "label": "제외 요소"},
    ]

    MERGE_ORDER = [
        "main", "item_type", "theme", "material",
        "style", "quality", "lighting", "camera", "composition",
    ]


NODE_CLASS_MAPPINGS = {
    "PromptArchiveCharacter": PromptArchiveCharacter,
    "PromptArchiveBackground": PromptArchiveBackground,
    "PromptArchiveItem": PromptArchiveItem,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "PromptArchiveCharacter": "Prompt Archive - 캐릭터",
    "PromptArchiveBackground": "Prompt Archive - 게임 배경",
    "PromptArchiveItem": "Prompt Archive - 게임 아이템",
}
