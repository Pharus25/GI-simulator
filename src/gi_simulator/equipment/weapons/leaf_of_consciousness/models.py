"""种识之叶的装备状态。"""
from gi_simulator.models.base import StrictModel


class LeafOfConsciousnessState(StrictModel):
    ready: bool = True
    delayed_pickup: bool = False
