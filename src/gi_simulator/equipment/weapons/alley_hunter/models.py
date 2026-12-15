"""暗巷猎手装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class AlleyHunterState(StrictModel):
    """街巷伏击层数（0～10 层）。"""
    stacks: int = Field(default=0, strict=True, ge=0, le=MAX_STACKS)
