"""Canonical state for Song of Broken Pines; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import SIGILS_TO_TRIGGER


class SongOfBrokenPinesState(StrictModel):
    """``sigils`` 为低语之符；``sigil_ready`` 为 0.3 秒限频，``cooling`` 为 20 秒冷却，``song_active`` 为 12 秒攻速窗口。"""
    sigils: int = Field(default=0, ge=0, lt=SIGILS_TO_TRIGGER, strict=True)
    sigil_ready: bool = Field(default=True, strict=True)
    cooling: bool = Field(default=False, strict=True)
    song_active: bool = Field(default=False, strict=True)
