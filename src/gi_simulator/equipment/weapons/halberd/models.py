"""钺矛的逐段显式输入模型。"""
from gi_simulator.models.base import StrictModel


class HalberdInputs(StrictModel):
    """逐段输入：10 秒冷却是否就绪（``ready``）。"""
    ready: bool | None = None
