"""Canonical state for Desert Pavilion Chronicle; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class DesertPavilionChronicleState(StrictModel):
    active: bool = Field(default=False, strict=True)
