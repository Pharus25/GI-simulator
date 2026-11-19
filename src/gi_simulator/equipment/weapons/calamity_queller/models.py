"""Canonical state for Calamity Queller; no clock."""
from pydantic import Field, model_validator
from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class CalamityQuellerState(StrictModel):
    """``active`` 表示圆顿存在，``stacks`` 为攻击力提升层数（0～6）。"""
    active: bool = Field(default=False, strict=True)
    stacks: int = Field(default=0, ge=0, le=MAX_STACKS, strict=True)

    @model_validator(mode='after')
    def stacks_need_window(self):
        if self.stacks and not self.active:
            raise ValueError('Consummation stacks require an active Consummation')
        return self
