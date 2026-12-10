"""Canonical state for Scarlet Proof; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class ScarletProofState(StrictModel):
    """``active`` 为触发星扩散后的十秒窗口。"""
    active: bool = Field(default=False, strict=True)
