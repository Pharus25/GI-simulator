"""Canonical state for Key of Khaj-Nisut; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class KeyOfKhajNisutState(StrictModel):
    """``stacks`` / ``stack_mastery``：宏大诗篇层数与叠加时计算的精通；``party_mastery``：队伍精通（0 表示未生效）。"""
    stacks: int = Field(default=0, ge=0, le=3, strict=True)
    stack_mastery: float = Field(default=0, ge=0, allow_inf_nan=False)
    party_mastery: float = Field(default=0, ge=0, allow_inf_nan=False)
    ready: bool = Field(default=True, strict=True)
