"""Canonical state for Aubade of Morningstar and Moon; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class AubadeState(StrictModel):
    """``grace``：装备者登场后尚未满 3 秒（期间仍保留后台增伤）；调用方或按帧适配器在 3 秒后结束。"""
    grace: bool = Field(default=False, strict=True)
