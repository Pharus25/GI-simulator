"""寒息的装备状态。"""
from gi_simulator.models.base import StrictModel


class FrostbreathState(StrictModel):
    atk_active: bool = False
    ready: bool = True
