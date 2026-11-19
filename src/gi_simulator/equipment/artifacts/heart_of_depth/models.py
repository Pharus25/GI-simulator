"""Canonical state for Heart of Depth; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class HeartOfDepthState(StrictModel):
    active: bool = Field(default=False, strict=True)
