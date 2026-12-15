"""镇山之钉的装备状态。"""
from gi_simulator.models.base import StrictModel


class MountainBracingBoltState(StrictModel):
    active: bool = False
