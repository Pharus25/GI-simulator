"""Structured execution records and persistent buff origins."""
from typing import Any, Literal

from pydantic import Field
from .base import StrictModel


class TraceEntry(StrictModel):
    sequence: int = 0
    kind: str
    source: str = ''
    mechanism_id: str | None = None
    message: str = ''
    status: Literal['triggered', 'skipped', 'info'] = 'triggered'
    phase: str | None = None
    hit_index: int | None = None
    details: dict[str, Any] = Field(default_factory=dict)


class BuffOrigin(StrictModel):
    """持久效果的来源；随效果复制和序列化，不参与数值计算。"""
    source: str
    mechanism_id: str | None = None
    owner_id: int | None = None


class BuffUsage(StrictModel):
    """Detached calculation inputs; values use result units, never input percentages."""
    name: str
    origin: BuffOrigin = Field(default_factory=lambda: BuffOrigin(source='external'))
    recipient_id: int
    values: dict[str, float] = Field(default_factory=dict)
    element: str | None = None
    timing: Literal['dynamic', 'snapshot'] = 'dynamic'
    category: Literal['buff', 'modifier'] = 'buff'
