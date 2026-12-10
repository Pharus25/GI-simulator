"""Canonical state for Kagura's Verity; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class KagurasVerityState(StrictModel):
    """``stacks`` 为神乐舞层数。"""
    stacks: int = Field(default=0, ge=0, le=MAX_STACKS, strict=True)
