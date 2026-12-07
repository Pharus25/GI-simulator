"""Canonical state and explicit caller input models for Wolf's Gravestone; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class WolfsGravestoneState(StrictModel):
    """``ready`` 为 30 秒触发冷却是否已就绪。"""
    ready: bool = Field(default=True, strict=True)


class WolfsGravestoneInputs(StrictModel):
    """显式输入：目标敌人生命值是否低于 30%（按帧战斗引擎暂不支持敌人生命值追踪，默认 False）。"""
    enemy_low_hp: bool = Field(default=False, strict=True)
