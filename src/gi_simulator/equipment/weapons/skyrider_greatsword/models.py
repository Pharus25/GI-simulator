"""飞天大御剑的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class SkyriderGreatswordState(StrictModel):
    stacks: int = Field(default=0, strict=True, ge=0, le=MAX_STACKS)
    ready: bool = True
