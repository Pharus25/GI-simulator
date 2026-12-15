"""冷寂迸音持久状态模型。"""
from gi_simulator.models.base import StrictModel


class SequenceOfSolitudeState(StrictModel):
    icd_ready: bool = True
