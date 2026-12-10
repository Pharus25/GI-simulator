"""Canonical state for Skyward Pride; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_BLADES


class SkywardPrideState(StrictModel):
    """``window`` 为 20 秒窗口是否开启，``blades_left`` 为剩余可发出的真空刃次数。"""
    window: bool = Field(default=False, strict=True)
    blades_left: int = Field(default=0, ge=0, le=MAX_BLADES, strict=True)
