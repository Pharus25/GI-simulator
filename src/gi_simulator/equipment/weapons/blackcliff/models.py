"""黑岩系列武器的装备状态与显式输入。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class BlackcliffState(StrictModel):
    """三个独立计时槽位（``slots``）与下一次覆盖的槽位索引（``next_slot``）。"""
    slots: list[bool] = Field(default_factory=lambda: [False, False, False], min_length=3, max_length=3)
    next_slot: int = Field(default=0, strict=True, ge=0, le=2)


class BlackcliffInputs(StrictModel):
    """显式输入：本次命中是否击败敌人（按帧战斗引擎单目标模型不会自动触发，默认 False，用后消费）。"""
    enemy_defeated: bool = Field(default=False, strict=True)
