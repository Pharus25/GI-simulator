"""Canonical state for Beyond the Chrysalis; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import SEQUENCE


class BeyondTheChrysalisState(StrictModel):
    """``next_effect`` 为下一次施放获得的效果序号；``devotion`` / ``defiance`` 为生效中的效果，``energy_ready`` 为能量限频。"""
    next_effect: int = Field(default=0, ge=0, lt=len(SEQUENCE), strict=True)
    devotion: bool = Field(default=False, strict=True)
    defiance: bool = Field(default=False, strict=True)
    energy_ready: bool = Field(default=True, strict=True)
