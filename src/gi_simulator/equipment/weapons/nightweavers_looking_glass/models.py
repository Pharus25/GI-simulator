"""Canonical state for Nightweaver's Looking Glass; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class NightweaversState(StrictModel):
    """``prayer_active``：终北圣言；``verse_active``：朔月诗篇。"""
    prayer_active: bool = Field(default=False, strict=True)
    verse_active: bool = Field(default=False, strict=True)
