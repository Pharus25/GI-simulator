"""银釭的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class SilverlightState(StrictModel):
    """``slots``：2 层「翦霞照水」（True 表示该层生效，各自独立计时）；
    ``next_slot``：下一层使用的槽位（满层时覆盖最早获得的一层）；
    ``stack_ready``：叠层 0.2 秒限频是否就绪。"""
    slots: list[bool] = Field(default_factory=lambda: [False] * MAX_STACKS, min_length=MAX_STACKS, max_length=MAX_STACKS)
    next_slot: int = Field(default=0, ge=0, le=MAX_STACKS - 1, strict=True)
    stack_ready: bool = Field(default=True, strict=True)
