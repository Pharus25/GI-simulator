"""Canonical state for Shimenawa's Reminiscence; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class ShimenawasReminiscenceState(StrictModel):
    active: bool = Field(default=False, strict=True)
