"""Canonical state for Everlasting Moonglow; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class EverlastingMoonglowState(StrictModel):
    """施放元素爆发后的回能窗口，以及 0.1 秒回能间隔。"""
    window: bool = Field(default=False, strict=True)
    ready: bool = Field(default=True, strict=True)
