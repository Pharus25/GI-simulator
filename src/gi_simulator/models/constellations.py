"""Explicit constellation configuration and caller-owned trigger state."""
from typing import Annotated, Literal

from pydantic import Field

from .base import StrictModel

ConstellationLevel = Annotated[int, Field(strict=True, ge=0, le=6)]
LevelMode = Literal['base', 'final']


class ConstellationResult(StrictModel):
    activated_durations: dict[Literal['c2', 'c4', 'c6'], float] = Field(default_factory=dict)
    c2_consumed: int = 0
    c4_consumed: int = 0
    c6_consumed: int = 0
    c4_mode: Literal['none', 'triggered', 'expected'] | None = None
    c4_probability: float = 0
    # Compatibility summaries of ActionResult.energy_events, not extra energy grants.
    energy_restored: float = Field(default=0, description='回能事件的兼容摘要，勿重复结算')
    expected_energy: float = Field(default=0, description='期望回能事件的兼容摘要，不能当作实际回能')


def constellation_level(character, override: int | None = None) -> int:
    """Read an override or Enka's unlocked flags without changing the character."""
    value = override if override is not None else sum(
        bool(item.unlocked) for item in getattr(character, 'constellations', [])
    )
    if type(value) is not int or not 0 <= value <= 6:
        raise ValueError('Constellation must be an integer from 0 to 6')
    return value
