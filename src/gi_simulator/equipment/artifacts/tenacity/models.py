"""Canonical state and explicit caller input models for this equipment."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class TenacityInputs(StrictModel):
    ready: bool | None = None
