"""Canonical state for Bloodstained Chivalry; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class BloodstainedChivalryState(StrictModel):
    """``enemy_defeated``：处于装备者击败敌人后的 10 秒内。引擎不模拟敌人死亡，由调用方声明（按帧战斗中保持到战斗结束，
    显式接口由调用方在 10 秒后关闭）。"""
    enemy_defeated: bool = Field(default=False, strict=True)
