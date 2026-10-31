"""Caller-owned Escoffier combat state."""
from typing import Literal
from pydantic import Field
from gi_simulator.models.base import StrictModel


class EscoffierState(StrictModel):
    """Escoffier state. The caller expires effects and confirms C6 timing.

    Zero remaining uses means inactive. This model has no clock; do not carry
    C2 beyond 15 seconds, or C4/C6 beyond their originating burst/skill.
    """
    source_id: Literal[10000112] = 10000112
    c2_stacks: int = Field(default=0, strict=True, ge=0, le=5)
    c4_remaining: int = Field(default=0, strict=True, ge=0, le=7)
    c4_mode: Literal['none', 'triggered', 'expected'] = 'expected'
    c6_remaining: int = Field(default=0, strict=True, ge=0, le=6)
    c6_ready: bool = Field(default=False, strict=True)
