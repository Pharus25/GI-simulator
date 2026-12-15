"""柔风游弦：圣咏层数、2 帧间隔与蛇信的死毒状态。"""
from pydantic import Field

from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class BreezeborneRefrainState(StrictModel):
    stacks: int = Field(default=0, strict=True, ge=0, le=MAX_STACKS)
    icd_ready: bool = True
    viper_active: bool = False
