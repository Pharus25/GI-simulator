"""救赎之斩持久状态模型。"""
from gi_simulator.models.base import StrictModel


class BladeOfAtonementState(StrictModel):
    em_active: bool = False
    atk_active: bool = False
