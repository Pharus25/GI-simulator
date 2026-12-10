"""Canonical state for Iron Sting; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class IronStingState(StrictModel):
    """``stacks``：层数（共用 6 秒持续时间）；``ready``：1 秒限频。"""
    stacks: int = Field(default=0, ge=0, le=2, strict=True)
    ready: bool = Field(default=True, strict=True)
