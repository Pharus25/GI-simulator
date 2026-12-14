"""船坞长剑的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_SYMBOLS


class TheDockhandsAssistantState(StrictModel):
    stacks: int = Field(default=0, strict=True, ge=0, le=MAX_SYMBOLS)
    ready: bool = True
    last_consumed: int = Field(default=0, strict=True, ge=0, le=MAX_SYMBOLS)
