"""Canonical state for Freedom-Sworn; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import SIGILS_TO_TRIGGER


class FreedomSwornState(StrictModel):
    """``sigils`` 为持有的奋起之符；``sigil_ready`` 为 0.5 秒限频，``cooling`` 为触发后的二十秒冷却。"""
    sigils: int = Field(default=0, ge=0, lt=SIGILS_TO_TRIGGER, strict=True)
    sigil_ready: bool = Field(default=True, strict=True)
    cooling: bool = Field(default=False, strict=True)
