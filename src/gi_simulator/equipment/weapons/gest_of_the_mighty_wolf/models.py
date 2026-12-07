"""Canonical state for Gest of the Mighty Wolf; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class GestOfTheMightyWolfState(StrictModel):
    """``stacks`` 为四风诗系层数，``ready`` 为 0.01 秒触发间隔是否已结束。"""
    stacks: int = Field(default=0, ge=0, le=MAX_STACKS, strict=True)
    ready: bool = Field(default=True, strict=True)
