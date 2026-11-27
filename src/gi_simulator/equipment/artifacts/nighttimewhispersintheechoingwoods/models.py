"""Canonical state for Nighttime Whispers in the Echoing Woods; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class NighttimeWhispersState(StrictModel):
    """``active``：施放元素战技后的 10 秒窗口。``enhanced``：处于结晶护盾庇护 / 附近有月笼（及其后 1 秒）；按帧战斗
    由战斗适配器维护，显式接口在装备者在场拾取结晶晶片时置为 True，由调用方到期。"""
    active: bool = Field(default=False, strict=True)
    enhanced: bool = Field(default=False, strict=True)
