"""暗巷闪光的装备状态模型。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class TheAlleyFlashState(StrictModel):
    """``active`` 为街巷游侠伤害提升当前是否生效。"""
    active: bool = Field(default=True, strict=True)
