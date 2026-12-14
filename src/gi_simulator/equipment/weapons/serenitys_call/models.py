"""谧音吹哨的装备状态。"""
from gi_simulator.models.base import StrictModel


class SerenitysCallState(StrictModel):
    active: bool = False
