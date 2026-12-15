"""苍纹角杯：冷却就绪状态。"""
from gi_simulator.models.base import StrictModel


class AshGravenDrinkingHornState(StrictModel):
    icd_ready: bool = True
