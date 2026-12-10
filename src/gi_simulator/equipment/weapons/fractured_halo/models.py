"""Canonical state for Fractured Halo; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class FracturedHaloState(StrictModel):
    """``attack_active``：施放战技或爆发后的攻击力窗口；``edict_active``：流电圣敕。"""
    attack_active: bool = Field(default=False, strict=True)
    edict_active: bool = Field(default=False, strict=True)
