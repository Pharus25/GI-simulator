"""嘟嘟可故事集：两个独立 6 秒增益窗口的状态。"""
from gi_simulator.models.base import StrictModel


class DodocoTalesState(StrictModel):
    charged_dmg_active: bool = False
    atk_active: bool = False
