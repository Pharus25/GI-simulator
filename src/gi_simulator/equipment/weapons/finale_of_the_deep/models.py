"""海渊终曲的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class FinaleOfTheDeepState(StrictModel):
    ready: bool = True
    collected_debt: float = Field(default=0.0, ge=0.0)
