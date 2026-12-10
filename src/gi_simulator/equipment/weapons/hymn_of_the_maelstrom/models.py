"""Canonical state for Hymn of the Maelstrom; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class HymnOfTheMaelstromState(StrictModel):
    """``stacks`` 为告真的蜜酿层数；``boosted`` 为冻结或星扩散后五秒的强化。"""
    stacks: int = Field(default=0, ge=0, le=MAX_STACKS, strict=True)
    boosted: bool = Field(default=False, strict=True)
