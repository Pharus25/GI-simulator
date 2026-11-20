"""Canonical state for Astral Vulture's Crimson Plumage; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class AstralVulturesCrimsonPlumageState(StrictModel):
    """``attack_active`` 为扩散后十二秒的攻击力提高。"""
    attack_active: bool = Field(default=False, strict=True)
