"""西福斯的月光的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class XiphosMoonlightState(StrictModel):
    self_er: float = Field(default=0.0, ge=0.0)
    party_er: float = Field(default=0.0, ge=0.0)
