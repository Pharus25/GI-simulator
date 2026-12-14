"""新枝的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class NewboughState(StrictModel):
    skill_active: bool = False
    stacks: int = Field(default=0, strict=True, ge=0, le=3)
    icd_ready: bool = True
