"""Explicit caller inputs for Sacrificial Sword; no persistent state."""
from gi_simulator.models.base import StrictModel


class SacrificialInputs(StrictModel):
    """逐段输入：``ready`` 为限频就绪且战技处于冷却中；``proc`` 为概率判定结果。"""
    ready: bool | None = None
    proc: bool | None = None
