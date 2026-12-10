"""Canonical state for Lightbearing Moonshard; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class LightbearingMoonshardState(StrictModel):
    """``skill_active``：装备者施放元素战技后的 5 秒窗口。"""
    skill_active: bool = Field(default=False, strict=True)
