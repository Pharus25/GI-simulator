"""Canonical state for Lumidouce Elegy; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class LumidouceElegyState(StrictModel):
    """``stacks``：增伤层数（共用 8 秒持续时间）；``energy_ready``：回能 12 秒限频。"""
    stacks: int = Field(default=0, strict=True, ge=0, le=MAX_STACKS)
    energy_ready: bool = Field(default=True, strict=True)
