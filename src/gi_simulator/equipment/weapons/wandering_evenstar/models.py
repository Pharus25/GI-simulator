"""流浪的晚星：当前锁定的自身与队友 Extra 固定攻击力状态。"""
from gi_simulator.models.base import StrictModel


class WanderingEvenstarState(StrictModel):
    """流浪的晚星持久状态：刷新时锁定的自身与队友 Extra 固定攻击力数值。"""

    self_attack: float = 0.0
    party_attack: float = 0.0
