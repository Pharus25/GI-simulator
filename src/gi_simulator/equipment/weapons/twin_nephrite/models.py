"""甲级宝珏的装备状态与显式输入模型。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class TwinNephriteState(StrictModel):
    """奔袭战术攻击力窗口是否激活。"""
    active: bool = False


class TwinNephriteInputs(StrictModel):
    """显式输入：本次命中是否击败敌人（按帧战斗引擎单目标模型不会自动触发，默认 False，用后消费）。"""
    enemy_defeated: bool = Field(default=False, strict=True)
