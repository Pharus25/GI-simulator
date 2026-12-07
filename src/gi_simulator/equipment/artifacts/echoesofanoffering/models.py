"""Canonical state and per-hit inputs for Echoes of an Offering; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class EchoesOfAnOfferingState(StrictModel):
    window: bool = Field(default=False, strict=True)  # 幽谷祝祀 0.05 秒窗口
    ready: bool = Field(default=True, strict=True)  # 0.2 秒判定间隔
    chance: float = Field(default=0.36, ge=0, allow_inf_nan=False)


class EchoesOfAnOfferingInputs(StrictModel):
    """逐段输入：``proc`` 为本次判定是否触发幽谷祝祀（概率不低于 100% 时可省略）。"""
    proc: bool | None = None
