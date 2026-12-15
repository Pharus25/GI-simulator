"""聊聊棒的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class TalkingStickState(StrictModel):
    """两种效果各自的 15 秒增益与 12 秒限频。"""
    attack_active: bool = Field(default=False, strict=True)
    attack_ready: bool = Field(default=True, strict=True)
    elemental_active: bool = Field(default=False, strict=True)
    elemental_ready: bool = Field(default=True, strict=True)
