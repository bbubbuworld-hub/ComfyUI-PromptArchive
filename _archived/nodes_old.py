import json
import os

import comfy.samplers

NODE_DIR = os.path.dirname(os.path.realpath(__file__))
PROMPT_ROOT = os.path.realpath(os.path.join(NODE_DIR, "..", "..", "prompts"))
PLACEHOLDER = "(prompts 폴더에 .json 파일이 없습니다 / no prompt files found)"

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

            rel_path = os.path.join(rel_root, filename) if rel_root != "." else filename
            files.append(rel_path.replace(os.sep, "/"))

    return sorted(files)


class PromptArchiveLoader:
    """prompts/ 아래의 저장된 프롬프트(.json)를 선택해서 불러오는 노드."""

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

        return {"required": {"prompt_file": (files,)}}

    def load(self, prompt_file):
        if prompt_file == PLACEHOLDER:
            return (
                "",
                "",
                "",
                DEFAULT_STEPS,
                DEFAULT_CFG,
                DEFAULT_SAMPLER,
                DEFAULT_SCHEDULER,
            )

        path = os.path.join(PROMPT_ROOT, prompt_file)
        if not os.path.isfile(path):
            return (
                "",
                "",
                "",
                DEFAULT_STEPS,
                DEFAULT_CFG,
                DEFAULT_SAMPLER,
                DEFAULT_SCHEDULER,
            )

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        positive = data.get("positive", "")
        negative = data.get("negative", "")
        tags = ", ".join(data.get("tags", []))

        settings = data.get("settings") or {}
        steps = settings.get("steps", DEFAULT_STEPS)
        cfg = settings.get("cfg", DEFAULT_CFG)
        sampler_name = settings.get("sampler_name", DEFAULT_SAMPLER)
        scheduler = settings.get("scheduler", DEFAULT_SCHEDULER)

        if sampler_name not in comfy.samplers.KSampler.SAMPLERS:
            sampler_name = DEFAULT_SAMPLER

        if scheduler not in comfy.samplers.KSampler.SCHEDULERS:
            scheduler = DEFAULT_SCHEDULER

        return (positive, negative, tags, steps, cfg, sampler_name, scheduler)


NODE_CLASS_MAPPINGS = {
    "PromptArchiveLoader": PromptArchiveLoader,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "PromptArchiveLoader": "Prompt Archive Loader",
}