"""Canonical state for Fragment of Harmonic Whimsy; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class HarmonicWhimsyState(StrictModel):
    stacks: int = Field(default=0, ge=0, le=3, strict=True)
