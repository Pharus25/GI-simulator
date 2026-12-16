"""Canonical state for Brave Heart; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class BraveheartState(StrictModel):
    """``enemy_above_half_hp``：敌人生命值高于 50%。引擎没有敌人生命值模型，由调用方声明（默认关闭，同 gcsim 非按血量模式）。"""
    enemy_above_half_hp: bool = Field(default=False, strict=True)
