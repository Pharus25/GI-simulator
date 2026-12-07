"""Canonical state for A Day Carved From Rising Winds; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class ADayCarvedFromRisingWindsState(StrictModel):
    active: bool = Field(default=False, strict=True)
