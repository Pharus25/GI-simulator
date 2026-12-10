"""Canonical state for Sunny Morning Sleep-In; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class SunnyMorningSleepInState(StrictModel):
    """三项元素精通提升各自的生效状态。"""
    swirl: bool = Field(default=False, strict=True)
    skill: bool = Field(default=False, strict=True)
    burst: bool = Field(default=False, strict=True)
