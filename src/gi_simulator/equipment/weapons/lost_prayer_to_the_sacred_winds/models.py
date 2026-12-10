"""四风原典的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class LostPrayerToTheSacredWindsState(StrictModel):
    """``stacks`` 为当前在场叠层数（0～4）。"""
    stacks: int = Field(default=0, strict=True, ge=0, le=MAX_STACKS)
