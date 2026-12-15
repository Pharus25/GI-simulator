"""乘浪的回旋：激活状态、生命值加成与冷却状态。"""
from pydantic import Field

from gi_simulator.models.base import StrictModel


class WaveridingWhirlState(StrictModel):
    active: bool = False
    hp_percent: float = Field(default=0.0, ge=0.0, allow_inf_nan=False)
    icd_ready: bool = True
