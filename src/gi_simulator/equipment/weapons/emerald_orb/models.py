"""翡玉法球的状态模型。"""
from gi_simulator.models.base import StrictModel


class EmeraldOrbState(StrictModel):
    """「激流」攻击力加成窗口是否激活。"""
    active: bool = False
