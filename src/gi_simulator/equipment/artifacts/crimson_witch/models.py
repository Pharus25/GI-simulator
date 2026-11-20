"""Canonical state for Crimson Witch of Flames; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class CrimsonWitchState(StrictModel):
    """施放元素战技获得的层数（共用十秒持续时间）。"""
    stacks: int = Field(default=0, ge=0, le=MAX_STACKS, strict=True)
