"""Shared hit context and state events; durations do not advance a clock."""
from typing import Literal
from pydantic import Field
from .base import StrictModel


class HitContext(StrictModel):
    """Explicit confirmation of hit and timing gates, one entry per damage component."""
    hit: bool = True
    critical: bool = False
    favonius_ready: bool | None = None
    favonius_proc: bool | None = None
    tenacity_ready: bool | None = None
    wither_ready: bool | None = None
    c6_ready: bool | None = None


class StateEvent(StrictModel):
    source_id: int
    key: str
    operation: Literal['activate', 'refresh', 'consume', 'clear']
    duration: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    amount: float | None = None
    target_id: int | None = None
