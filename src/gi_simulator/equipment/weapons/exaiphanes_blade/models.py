"""Canonical state for Exaiphanes Blade; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class ExaiphanesBladeState(StrictModel):
    """``window`` 为攻击力提升生效中，``ready`` 为 5 秒冷却已结束。"""
    window: bool = Field(default=False, strict=True)
    ready: bool = Field(default=True, strict=True)
