"""图莱杜拉的回忆的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class TulaytullahsRemembranceState(StrictModel):
    """``active`` 为 14 秒战技窗口是否开启，``stacks`` 为当前层数（0～10），``ready`` 为 0.3 秒普攻叠层间隔。"""
    active: bool = Field(default=False, strict=True)
    stacks: int = Field(default=0, strict=True, ge=0, le=MAX_STACKS)
    ready: bool = Field(default=True, strict=True)
