"""冬极白星 的装备状态；无时钟。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class PolarStarState(StrictModel):
    """四类伤害各自独立计 1 层白夜极星（12 秒）。"""
    normal: bool = Field(default=False, strict=True)
    charged: bool = Field(default=False, strict=True)
    skill: bool = Field(default=False, strict=True)
    burst: bool = Field(default=False, strict=True)
