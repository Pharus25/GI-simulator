"""Canonical state and explicit caller input models for this equipment."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class AzurelightState(StrictModel):
    active: bool = False
