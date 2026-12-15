"""拾慧铸熔持久状态模型。"""
from gi_simulator.models.base import StrictModel


class FlameForgedInsightState(StrictModel):
    active: bool = False
    ready: bool = True
