"""钟剑的装备状态。"""
from gi_simulator.models.base import StrictModel


class TheBellState(StrictModel):
    shield_active: bool = False
    ready: bool = True
