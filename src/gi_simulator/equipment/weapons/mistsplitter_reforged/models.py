"""Canonical state for Mistsplitter Reforged; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class MistsplitterReforgedState(StrictModel):
    """普攻巴印与爆发巴印；能量巴印按当前能量实时判断。"""
    normal: bool = Field(default=False, strict=True)
    burst: bool = Field(default=False, strict=True)
