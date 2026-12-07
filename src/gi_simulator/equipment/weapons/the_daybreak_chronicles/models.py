"""黎明破晓之史的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class TheDaybreakChroniclesState(StrictModel):
    normal_stacks: int = Field(default=6, strict=True, ge=0, le=6)
    skill_stacks: int = Field(default=6, strict=True, ge=0, le=6)
    burst_stacks: int = Field(default=6, strict=True, ge=0, le=6)
    normal_icd_ready: bool = True
    skill_icd_ready: bool = True
    burst_icd_ready: bool = True
