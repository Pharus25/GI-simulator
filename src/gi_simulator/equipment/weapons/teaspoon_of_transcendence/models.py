"""Canonical state for A Teaspoon of Transcendence; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class TeaspoonOfTranscendenceState(StrictModel):
    """``stacks`` 为超越层数；``ready`` 为 0.2 秒叠层间隔。"""
    stacks: int = Field(default=0, ge=0, le=MAX_STACKS, strict=True)
    ready: bool = Field(default=True, strict=True)
