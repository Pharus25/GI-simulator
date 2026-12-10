"""Canonical state for Husk of Opulent Dreams; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class HuskOfOpulentDreamsState(StrictModel):
    stacks: int = Field(default=0, ge=0, le=4, strict=True)
    ready: bool = Field(default=True, strict=True)
