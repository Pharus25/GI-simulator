"""Canonical state for Uraku Misugiri; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class UrakuMisugiriState(StrictModel):
    """``boosted``：场上角色造成岩元素伤害后的 15 秒强化。"""
    boosted: bool = Field(default=False, strict=True)
