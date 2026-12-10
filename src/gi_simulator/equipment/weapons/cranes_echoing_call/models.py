"""鹤鸣余音的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class CranesEchoingCallState(StrictModel):
    buff_active: bool = Field(default=False, strict=True)
    energy_ready: bool = Field(default=True, strict=True)
