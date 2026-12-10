"""Canonical state for Beacon of the Reed Sea; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class BeaconOfTheReedSeaState(StrictModel):
    """``skill_active`` 与 ``damaged_active`` 分别为战技命中与受伤触发的 8 秒攻击力增益状态。"""
    skill_active: bool = Field(default=False, strict=True)
    damaged_active: bool = Field(default=False, strict=True)
