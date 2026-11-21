"""Canonical state for Vourukasha's Glow; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class VourukashasGlowState(StrictModel):
    """``slots``：5 个独立计时的层（True 表示该层生效）；``next_slot``：下一层使用的槽位。"""
    slots: list[bool] = Field(default_factory=lambda: [False] * 5, min_length=5, max_length=5)
    next_slot: int = Field(default=0, ge=0, le=4, strict=True)
