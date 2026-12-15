"""饰铁之花持久状态模型。"""
from gi_simulator.models.base import StrictModel


class MailedFlowerState(StrictModel):
    active: bool = False
