"""王下近侍的装备状态。"""
from gi_simulator.models.base import StrictModel


class KingsSquireState(StrictModel):
    active: bool = False
    icd_ready: bool = True
