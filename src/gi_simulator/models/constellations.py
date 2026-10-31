"""Explicit constellation configuration and caller-owned trigger state."""
from typing import Annotated, Literal

from pydantic import Field

from .base import StrictModel

ConstellationLevel = Annotated[int, Field(strict=True, ge=0, le=6)]
LevelMode = Literal['base', 'final']


class ConstellationContext(StrictModel):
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


class ConstellationResult(StrictModel):
    context: ConstellationContext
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


def talent_level(combat: str, level: int, constellation: int, mode: LevelMode) -> int:
    if mode == 'final':
        return level
    upgraded = (combat == 'combat2' and constellation >= 3) or (
        combat == 'combat3' and constellation >= 5)
    return min(15, level + (3 if upgraded else 0))


def burst_first_talent_level(combat, level, constellation, mode):
    """C3 Burst / C5 Skill progression shared by Skirk and Furina."""
    threshold = {'combat2': 5, 'combat3': 3}.get(combat)
    if mode == 'base' and threshold is not None and constellation >= threshold:
        return min(15, level + 3)
    return level
