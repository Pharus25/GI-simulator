"""Canonical state for Celestial Gift; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class CelestialGiftState(StrictModel):
    """``active`` 为施放元素战技后的二十秒（凡世颂歌按当前场上角色元素的加成依此判断）。"""
    active: bool = Field(default=False, strict=True)
