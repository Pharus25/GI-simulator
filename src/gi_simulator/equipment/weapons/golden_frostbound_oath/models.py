"""霜结的誓金枝的装备状态。"""
from gi_simulator.models.base import StrictModel


class GoldenFrostboundOathState(StrictModel):
    self_active: bool = False
    team_active: bool = False
