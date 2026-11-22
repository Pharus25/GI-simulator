"""Canonical state for Tome of the Eternal Flow; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class TomeOfTheEternalFlowState(StrictModel):
    stacks: int = Field(default=0, ge=0, le=3, strict=True)
    ready: bool = Field(default=True, strict=True)
    energy_ready: bool = Field(default=True, strict=True)
