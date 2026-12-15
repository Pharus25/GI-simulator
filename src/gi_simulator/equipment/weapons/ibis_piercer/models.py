"""鹮穿之喙的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class IbisPiercerState(StrictModel):
    stacks: int = Field(default=0, strict=True, ge=0, le=2)
    icd_ready: bool = True
