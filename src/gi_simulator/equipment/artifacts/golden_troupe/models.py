"""Canonical state and explicit caller input models for this equipment."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class GoldenTroupeState(StrictModel):
    recent_switch: bool = False
