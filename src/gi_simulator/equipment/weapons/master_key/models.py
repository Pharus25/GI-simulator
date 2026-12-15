"""万能钥匙持久状态模型。"""
from gi_simulator.models.base import StrictModel


class MasterKeyState(StrictModel):
    active: bool = False
