"""无垠蔚蓝之歌：叠层、激活与内置冷却状态。"""
from pydantic import Field

from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class BalladOfTheBoundlessBlueState(StrictModel):
    stacks: int = Field(default=0, strict=True, ge=0, le=MAX_STACKS)
    active: bool = False
    icd_ready: bool = True
