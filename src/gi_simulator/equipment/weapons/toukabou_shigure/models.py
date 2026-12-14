"""东花坊时雨的装备状态与显式输入。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class ToukabouShigureState(StrictModel):
    """「纸伞作祟」是否激活（``active``）与是否已过 15 秒限频（``ready``）。"""
    active: bool = Field(default=False, strict=True)
    ready: bool = Field(default=True, strict=True)


class ToukabouShigureInputs(StrictModel):
    """显式输入：本次命中是否击败处于「纸伞作祟」状态下的敌人（按帧战斗单目标模型不会自动触发，用后消费）。"""
    enemy_defeated: bool = Field(default=False, strict=True)
