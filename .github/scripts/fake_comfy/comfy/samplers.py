"""CI 전용 가짜(stub) comfy.samplers 모듈.

nodes.py는 RETURN_TYPES 선언 시 comfy.samplers.KSampler.SAMPLERS/SCHEDULERS를
정적 콤보 목록으로만 참조하고 실제 샘플링 로직은 호출하지 않는다. 실제 ComfyUI/torch를
설치하지 않고도 nodes.py를 import할 수 있도록, 이 두 리스트만 흉내 낸 최소 stub이다.
실제 샘플러 구현은 포함하지 않으며 값 자체의 정확성은 검증 대상이 아니다.
"""


class KSampler:
    SAMPLERS = ["euler", "euler_ancestral", "dpmpp_2m"]
    SCHEDULERS = ["simple", "karras", "normal"]
