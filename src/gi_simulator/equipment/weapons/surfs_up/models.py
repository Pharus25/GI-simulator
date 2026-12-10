"""Canonical state for Surf's Up; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class SurfsUpState(StrictModel):
    """``active``：14 秒效果期间；``stacks``：炽夏层数（溢出时可暂为 5）；``ready``：15 秒触发限频；
    ``lose_ready`` / ``gain_ready``：移除 / 增加各自的 1.5 秒限频。"""
    active: bool = Field(default=False, strict=True)
    stacks: int = Field(default=0, ge=0, le=5, strict=True)
    ready: bool = Field(default=True, strict=True)
    lose_ready: bool = Field(default=True, strict=True)
    gain_ready: bool = Field(default=True, strict=True)
