"""Canonical state for Unfinished Reverie; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class UnfinishedReverieState(StrictModel):
    """``stacks``：增伤层数（每层 10%），开场为 5（gcsim 默认已脱离战斗）；按帧战斗由燃烧检查维护，显式接口由调用方给出。"""
    stacks: int = Field(default=MAX_STACKS, strict=True, ge=0, le=MAX_STACKS)
