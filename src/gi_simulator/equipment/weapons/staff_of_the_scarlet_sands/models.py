"""赤沙之杖 的装备状态与显式输入。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class StaffOfTheScarletSandsState(StrictModel):
    """``stacks`` 为赤沙之梦层数，``icd_count`` 为 0.3 秒内已触发的叠层计数。"""
    stacks: int = Field(default=0, ge=0, le=MAX_STACKS, strict=True)
    icd_count: int = Field(default=0, ge=0, le=MAX_STACKS, strict=True)
