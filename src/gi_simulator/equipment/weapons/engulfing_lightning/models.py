"""Canonical state for Engulfing Lightning; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class EngulfingLightningState(StrictModel):
    """``active``：施放元素爆发后的充能提升窗口。"""
    active: bool = Field(default=False, strict=True)
