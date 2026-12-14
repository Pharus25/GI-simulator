"""宗室系列武器的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class RoyalState(StrictModel):
    stacks: int = Field(default=0, strict=True, ge=0, le=5)
    ready: bool = True
