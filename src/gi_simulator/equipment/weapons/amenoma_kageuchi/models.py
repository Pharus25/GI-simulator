"""天目影打刀的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class AmenomaKageuchiState(StrictModel):
    seeds: int = Field(default=0, strict=True, ge=0, le=3)
    ready: bool = True
