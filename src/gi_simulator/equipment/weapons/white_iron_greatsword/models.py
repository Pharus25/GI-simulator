"""白铁大剑与反曲弓的显式输入模型。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class WhiteIronGreatswordInputs(StrictModel):
    """显式输入：本次命中是否击败敌人（按帧战斗引擎单目标模型不会自动触发，默认 False，用后消费）。"""
    enemy_defeated: bool = Field(default=False, strict=True)
