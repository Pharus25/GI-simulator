"""Canonical state and explicit caller input models for this equipment."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class SplendorState(StrictModel):
    skill_stacks: int = Field(default=0, ge=0, le=3, strict=True)
    hp_stacks: int = Field(default=0, ge=0, le=2, strict=True)


class SplendorTriggers(StrictModel):
    self_ready: bool | None = None
    teammate_ready: bool | None = None
