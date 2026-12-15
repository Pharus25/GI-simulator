"""风信之锋持久状态模型。"""
from gi_simulator.models.base import StrictModel


class MissiveWindspearState(StrictModel):
    active: bool = False
