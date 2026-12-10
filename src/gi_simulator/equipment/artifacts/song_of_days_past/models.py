"""Canonical state for Song of Days Past; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_RECORDED, WAVES_HITS


class SongOfDaysPastState(StrictModel):
    """``yearning`` 与 ``recorded`` 为渴盼及其记录量；``waves`` 为彼时的浪潮剩余次数，``wave_damage`` 为每次附加伤害。"""
    yearning: bool = Field(default=False, strict=True)
    recorded: float = Field(default=0, ge=0, le=MAX_RECORDED, allow_inf_nan=False)
    waves: int = Field(default=0, ge=0, le=WAVES_HITS, strict=True)
    wave_damage: float = Field(default=0, ge=0, allow_inf_nan=False)
