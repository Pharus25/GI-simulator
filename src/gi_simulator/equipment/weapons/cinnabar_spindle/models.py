"""辰砂之纺锤的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class CinnabarSpindleState(StrictModel):
    """是否处于加成窗口（``active``）与是否已过限频（``ready``）。"""
    active: bool = Field(default=False, strict=True)
    ready: bool = Field(default=True, strict=True)
