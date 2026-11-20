"""Canonical state for Fleuve Cendre Ferryman; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class FleuveCendreFerrymanState(StrictModel):
    """``recharge`` 为施放元素战技后五秒的充能提升。"""
    recharge: bool = Field(default=False, strict=True)
