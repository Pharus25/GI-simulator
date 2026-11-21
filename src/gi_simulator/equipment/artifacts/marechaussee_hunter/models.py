"""Canonical state for Marechaussee Hunter; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class MarechausseeHunterState(StrictModel):
    stacks: int = Field(default=0, ge=0, le=3, strict=True)
