"""Canonical state for Gilded Dreams; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class GildedDreamsState(StrictModel):
    """``active``：反应后的 8 秒强化（同时也是 8 秒限频）。"""
    active: bool = Field(default=False, strict=True)
