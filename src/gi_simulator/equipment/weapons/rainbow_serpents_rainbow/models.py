"""虹蛇的雨弦持久状态模型。"""
from gi_simulator.models.base import StrictModel


class RainbowSerpentsRainbowState(StrictModel):
    active: bool = False
