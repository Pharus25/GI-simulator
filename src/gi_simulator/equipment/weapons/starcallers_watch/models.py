"""Canonical state for Starcaller's Watch; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class StarcallersWatchState(StrictModel):
    """``mirror_active`` 表示照夜之镜存在；``ready`` 为十四秒限频是否就绪。"""
    mirror_active: bool = Field(default=False, strict=True)
    ready: bool = Field(default=True, strict=True)
