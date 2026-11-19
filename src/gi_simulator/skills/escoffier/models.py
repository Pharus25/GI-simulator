"""Caller-owned Escoffier combat state."""
from typing import ClassVar, Literal
from gi_simulator.catalog.references import CharacterId
from pydantic import Field
from gi_simulator.models.character_state import OwnedCharacterState
from gi_simulator.catalog.characters import CharacterIdentity, ESCOFFIER
from .definition import C2_STACKS, C4_USES, C6_USES


class EscoffierState(OwnedCharacterState):
    """Escoffier state. The caller expires effects and confirms C6 timing.

    Zero remaining uses means inactive. This model has no clock; do not carry
    C2 beyond 15 seconds, or C4/C6 beyond their originating burst/skill.
    """
    owner: ClassVar[CharacterIdentity] = ESCOFFIER
    source_id: CharacterId = ESCOFFIER.character_id
    c2_stacks: int = Field(default=0, strict=True, ge=0, le=C2_STACKS)
    c4_remaining: int = Field(default=0, strict=True, ge=0, le=C4_USES)
    c4_mode: Literal['none', 'triggered', 'expected'] = 'expected'
    c6_remaining: int = Field(default=0, strict=True, ge=0, le=C6_USES)
    c6_ready: bool = Field(default=False, strict=True)
