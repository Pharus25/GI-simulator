"""硕果钩持久状态模型。"""
from gi_simulator.models.base import StrictModel


class FruitfulHookState(StrictModel):
    active: bool = False
