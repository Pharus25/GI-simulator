"""罗网勾针持久状态模型。"""
from gi_simulator.models.base import StrictModel


class SnareHookState(StrictModel):
    active: bool = False
