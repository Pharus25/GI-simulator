"""Canonical state for Cashflow Supervision; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class CashflowSupervisionState(StrictModel):
    """``stacks`` 为黄金的血潮层数；``ready`` 为 0.3 秒触发间隔。"""
    stacks: int = Field(default=0, ge=0, le=MAX_STACKS, strict=True)
    ready: bool = Field(default=True, strict=True)
