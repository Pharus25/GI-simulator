"""Canonical state and explicit caller input models for this equipment."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class FinaleState(StrictModel):
    normal_blocked: bool = False
    burst_blocked: bool = False
