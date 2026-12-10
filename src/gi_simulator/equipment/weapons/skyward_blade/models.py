"""Canonical state for Skyward Blade; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class SkywardBladeState(StrictModel):
    """破空之势是否持续中。"""
    window: bool = Field(default=False, strict=True)
