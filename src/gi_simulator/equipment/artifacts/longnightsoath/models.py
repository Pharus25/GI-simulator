"""Canonical state for Long Night's Oath; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class LongNightsOathState(StrictModel):
    """``slots``：5 层永照的流辉（True 表示该层生效，各自独立计时）；``next_slot``：下一层使用的槽位（最早获得的一层）；
    ``plunge_ready`` / ``charged_ready`` / ``skill_ready``：三种来源各自的 1 秒间隔。"""
    slots: list[bool] = Field(default_factory=lambda: [False] * 5, min_length=5, max_length=5)
    next_slot: int = Field(default=0, ge=0, le=4, strict=True)
    plunge_ready: bool = Field(default=True, strict=True)
    charged_ready: bool = Field(default=True, strict=True)
    skill_ready: bool = Field(default=True, strict=True)
