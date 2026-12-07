"""Canonical state for Athame Artis; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class AthameArtisState(StrictModel):
    """「白昼之刃」自身攻击力加成窗口及队伍是否拥有魔导·秘仪。"""
    active: bool = Field(default=False, strict=True)
    rite: bool = Field(default=False, strict=True)
