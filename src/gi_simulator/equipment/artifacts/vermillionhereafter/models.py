"""Canonical state for Vermillion Hereafter; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class VermillionHereafterState(StrictModel):
    active: bool = Field(default=False, strict=True)
    stacks: int = Field(default=0, ge=0, le=4, strict=True)
    ready: bool = Field(default=True, strict=True)
