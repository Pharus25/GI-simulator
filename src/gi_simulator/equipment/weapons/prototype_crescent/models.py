"""试作澹月装备状态与显式输入。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class PrototypeCrescentState(StrictModel):
    """当前攻击力加成是否激活。"""
    active: bool = False


class PrototypeCrescentInputs(StrictModel):
    """显式输入：本次重击是否命中要害（默认 False，用后消费）。"""
    weak_point_hit: bool = Field(default=False, strict=True)
