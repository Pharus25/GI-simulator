"""幽夜华尔兹的装备状态。"""
from gi_simulator.models.base import StrictModel


class MitternachtswaltzState(StrictModel):
    skill_dmg_active: bool = False
    normal_dmg_active: bool = False
    ready: bool = True
