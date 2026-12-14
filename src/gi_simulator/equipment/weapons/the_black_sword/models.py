"""黑剑的装备状态模型。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class TheBlackSwordState(StrictModel):
    """``ready`` 为 5 秒暴击回复冷却是否已就绪。"""
    ready: bool = Field(default=True, strict=True)
