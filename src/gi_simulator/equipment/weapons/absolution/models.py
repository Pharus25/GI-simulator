"""Canonical state for Absolution; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class AbsolutionState(StrictModel):
    """``stacks`` 为死之契层数。"""
    stacks: int = Field(default=0, ge=0, le=MAX_STACKS, strict=True)
