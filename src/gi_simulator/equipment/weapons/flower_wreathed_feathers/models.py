"""缀花之翎持久状态模型。"""
from gi_simulator.models.base import StrictModel


class FlowerWreathedFeathersState(StrictModel):
    stacks: int = 0
    icd_ready: bool = True
    aiming: bool = False
    leave_src: int | None = None
    leave_seq: int = 0
