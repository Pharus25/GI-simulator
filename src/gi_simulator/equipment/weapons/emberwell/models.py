"""引火之源的装备状态。"""
from gi_simulator.models.base import StrictModel


class EmberwellState(StrictModel):
    attack_active: bool = False
    stellar_active: bool = False
