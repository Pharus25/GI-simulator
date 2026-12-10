"""Canonical state for Fang of the Mountain King; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class FangOfTheMountainKingState(StrictModel):
    """``slots``：6 个独立计时的悬木祝赐（True 表示生效）；``next_slot``：下一层使用的槽位（每层持续时间相同，
    轮换即替换最早获得的层，与 gcsim 一致）；``skill_ready`` / ``reaction_ready``：两种获取方式的限频。"""
    slots: list[bool] = Field(default_factory=lambda: [False] * MAX_STACKS, min_length=MAX_STACKS,
                              max_length=MAX_STACKS)
    next_slot: int = Field(default=0, ge=0, le=MAX_STACKS - 1, strict=True)
    skill_ready: bool = Field(default=True, strict=True)
    reaction_ready: bool = Field(default=True, strict=True)
