"""流月针 的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class CrescentPikeState(StrictModel):
    active: bool = Field(default=False, strict=True)
