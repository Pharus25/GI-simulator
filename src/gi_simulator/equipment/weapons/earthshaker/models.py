"""撼地者持久状态模型。"""
from gi_simulator.models.base import StrictModel


class EarthshakerState(StrictModel):
    active: bool = False
