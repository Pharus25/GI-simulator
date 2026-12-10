"""Canonical state for Thundering Pulse; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class ThunderingPulseState(StrictModel):
    """普攻巴印与战技巴印；能量巴印按当前能量实时判断。"""
    normal: bool = Field(default=False, strict=True)
    skill: bool = Field(default=False, strict=True)
