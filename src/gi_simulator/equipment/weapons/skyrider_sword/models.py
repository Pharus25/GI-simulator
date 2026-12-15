"""飞天御剑的状态模型。"""
from gi_simulator.models.base import StrictModel


class SkyriderSwordState(StrictModel):
    """「决心」攻击力加成窗口是否激活。"""
    active: bool = False
