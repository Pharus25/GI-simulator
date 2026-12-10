"""Canonical state for Aquila Favonia; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class AquilaFavoniaState(StrictModel):
    """``ready``：15 秒冷却已结束。"""
    ready: bool = Field(default=True, strict=True)
