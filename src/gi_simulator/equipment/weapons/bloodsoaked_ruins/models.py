"""Canonical state for Bloodsoaked Ruins; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class BloodsoakedRuinsState(StrictModel):
    """``burst_active``：爆发后 3.5 秒窗口；``requiem_active``：荒落的挽歌；``ready``：回能限频是否就绪。"""
    burst_active: bool = Field(default=False, strict=True)
    requiem_active: bool = Field(default=False, strict=True)
    ready: bool = Field(default=True, strict=True)
