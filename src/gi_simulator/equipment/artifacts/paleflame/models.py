"""Canonical state for Pale Flame; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class PaleFlameState(StrictModel):
    stacks: int = Field(default=0, ge=0, le=2, strict=True)
    ready: bool = Field(default=True, strict=True)
