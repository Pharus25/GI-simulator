"""雪葬的星银的逐段显式输入模型。"""
from gi_simulator.models.base import StrictModel


class SnowtombedStarsilverInputs(StrictModel):
    """逐段输入：冷却是否就绪（``ready``）与概率是否命中（``proc``）。"""
    ready: bool | None = None
    proc: bool | None = None
