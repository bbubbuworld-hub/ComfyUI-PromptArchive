import json
import os

import comfy.samplers

NODE_DIR = os.path.dirname(os.path.realpath(__file__))
PROMPT_ROOT = os.path.realpath(os.path.join(NODE_DIR, "..", "..", "prompts"))
PLACEHOLDER = "(prompts 폴더에 .json 파일이 없습니다 / no prompt files found)"
NONE_OPTION = "(사용 안함 / none)"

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


def _read_prompt_file(rel_path):
    if not rel_path or rel_path in (PLACEHOLDER, NONE_OPTION):
        return None

    path = os.path.join(PROMPT_ROOT, rel_path)

    if not os.path.isfile(path):
        return None

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _join(*parts):
    return ", ".join(part for part in parts if part)


class PromptArchiveLoader:
    """저장된 프롬프트 JSON을 선택하고 자동으로 합쳐 불러오는 노드."""

    CATEGORY = "prompt_archive"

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

    @classmethod
    def INPUT_TYPES(cls):
        files = _scan_prompt_files()

        if not files:
            files = [PLACEHOLDER]
            optional_files = [NONE_OPTION]
        else:
            optional_files = [NONE_OPTION] + files

        return {
            "required": {
                "prompt_file": (files,),
            },
            "optional": {
                "quality_file": (optional_files,),
                "negative_file": (optional_files,),
            },
        }

    def load(
        self,
        prompt_file,
        quality_file=NONE_OPTION,
        negative_file=NONE_OPTION,
    ):
        main_data = _read_prompt_file(prompt_file) or {}
        quality_data = _read_prompt_file(quality_file) or {}
        negative_data = _read_prompt_file(negative_file) or {}

        positive = _join(
            main_data.get("positive", ""),
            quality_data.get("positive", ""),
        )

        negative = _join(
            main_data.get("negative", ""),
            negative_data.get("negative", ""),
        )

        tag_list = []

        for data in (main_data, quality_data, negative_data):
            for tag in data.get("tags", []):
                if tag not in tag_list:
                    tag_list.append(tag)

        tags = ", ".join(tag_list)

        settings = main_data.get("settings") or {}

        steps = settings.get("steps", DEFAULT_STEPS)
        cfg = settings.get("cfg", DEFAULT_CFG)
        sampler_name = settings.get("sampler_name", DEFAULT_SAMPLER)
        scheduler = settings.get("scheduler", DEFAULT_SCHEDULER)

        if sampler_name not in comfy.samplers.KSampler.SAMPLERS:
            sampler_name = DEFAULT_SAMPLER

        if scheduler not in comfy.samplers.KSampler.SCHEDULERS:
            scheduler = DEFAULT_SCHEDULER

        return (
            positive,
            negative,
            tags,
            steps,
            cfg,
            sampler_name,
            scheduler,
        )


NODE_CLASS_MAPPINGS = {
    "PromptArchiveLoader": PromptArchiveLoader,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "PromptArchiveLoader": "Prompt Archive Loader",
}