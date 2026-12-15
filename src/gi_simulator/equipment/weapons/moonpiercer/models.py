"""贯月矢的装备状态。"""
from gi_simulator.models.base import StrictModel


class MoonpiercerState(StrictModel):
    ready: bool = True
    delayed_pickup: bool = False
