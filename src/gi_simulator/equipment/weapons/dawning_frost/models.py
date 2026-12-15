"""霜辰状态模型。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class DawningFrostState(StrictModel):
    ca_active: bool = Field(default=False, strict=True)
    skill_active: bool = Field(default=False, strict=True)
