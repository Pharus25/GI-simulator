"""雷泽的持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, RAZOR
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import MAX_SIGILS


class RazorState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = RAZOR
    source_id: CharacterId = RAZOR.character_id
    sigils: int = Field(default=0, strict=True, ge=0, le=MAX_SIGILS)
    burst_active: bool = False
    burst_level: int = Field(default=10, strict=True, ge=1, le=15)
    c1_active: bool = False
    c2_enemy_below_30: bool = False
    c6_ready: bool = True
    wolf_normal_multiplier: float = 1.0
    battle_managed: bool = False
