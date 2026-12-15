"""匣里日月：两个独立 6 秒增伤窗口的状态。"""
from gi_simulator.models.base import StrictModel


class SolarPearlState(StrictModel):
    skill_burst_dmg_active: bool = False
    normal_dmg_active: bool = False
