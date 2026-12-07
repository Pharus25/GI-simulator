"""猎人之径 的装备状态；无时钟。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import HUNT_CHARGES


class HuntersPathState(StrictModel):
    """``active`` 与 ``charges`` 为无休止的狩猎（至多 12 次），``ready`` 为 12 秒冷却。"""
    active: bool = Field(default=False, strict=True)
    charges: int = Field(default=0, ge=0, le=HUNT_CHARGES, strict=True)
    ready: bool = Field(default=True, strict=True)
