"""Canonical state for Verdict; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import SEAL_MAX


class VerdictState(StrictModel):
    """``seals``：约印数量。``clearing``：元素战技已造成伤害、0.2 秒后移除约印。``lunar_ready``：月结晶获取限频。"""
    seals: int = Field(default=0, strict=True, ge=0, le=SEAL_MAX)
    clearing: bool = Field(default=False, strict=True)
    lunar_ready: bool = Field(default=True, strict=True)
