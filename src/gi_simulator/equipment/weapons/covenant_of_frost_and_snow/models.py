"""霜雪誓约持久状态模型。"""
from gi_simulator.models.base import StrictModel


class CovenantOfFrostAndSnowState(StrictModel):
    active: bool = False
