"""暗巷的酒与诗：5 秒攻击力加成窗口状态。"""
from gi_simulator.models.base import StrictModel


class WineAndSongState(StrictModel):
    active: bool = False
