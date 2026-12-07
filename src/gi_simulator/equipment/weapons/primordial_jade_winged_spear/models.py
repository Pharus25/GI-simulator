"""和璞鸢 的装备状态与显式输入。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class PrimordialJadeWingedSpearState(StrictModel):
    """``stacks`` 为攻击力层数，``ready`` 为 0.3 秒叠层间隔是否已结束。"""
    stacks: int = Field(default=0, ge=0, le=MAX_STACKS, strict=True)
    ready: bool = Field(default=True, strict=True)
