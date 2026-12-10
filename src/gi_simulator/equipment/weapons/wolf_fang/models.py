"""Canonical state for Wolf-Fang; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class WolfFangState(StrictModel):
    """元素战技与元素爆发各自的暴击率层数与 0.1 秒叠层间隔。"""
    skill: int = Field(default=0, ge=0, le=MAX_STACKS, strict=True)
    burst: int = Field(default=0, ge=0, le=MAX_STACKS, strict=True)
    skill_ready: bool = Field(default=True, strict=True)
    burst_ready: bool = Field(default=True, strict=True)
