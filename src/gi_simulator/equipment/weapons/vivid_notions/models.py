"""溢彩心念的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class VividNotionsState(StrictModel):
    plunge_active: bool = Field(default=False, strict=True)
    skill_burst_active: bool = Field(default=False, strict=True)
