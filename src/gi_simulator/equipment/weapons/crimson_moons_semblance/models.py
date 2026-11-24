"""赤月之形的装备状态；无时钟。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class CrimsonMoonsSemblanceState(StrictModel):
    """``ready``：重击命中可以再次赋予生命之契（14 秒间隔）。"""
    ready: bool = Field(default=True, strict=True)
