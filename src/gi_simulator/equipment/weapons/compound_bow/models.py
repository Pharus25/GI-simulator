"""钢轮弓的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class CompoundBowState(StrictModel):
    stacks: int = Field(default=0, strict=True, ge=0, le=4)
    ready: bool = True
