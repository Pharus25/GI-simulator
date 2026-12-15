"""遗祀玉珑：增益激活状态。"""
from gi_simulator.models.base import StrictModel


class SacrificialJadeState(StrictModel):
    active: bool = False
