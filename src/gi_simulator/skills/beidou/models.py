"""北斗的持久状态。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import BEIDOU, CharacterIdentity
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class BeidouState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = BEIDOU
    source_id: CharacterId = BEIDOU.character_id
    burst_active: bool = False
    burst_level: int = Field(default=10, strict=True, ge=1, le=15)
    a4_active: bool = False
    c4_active: bool = False
    battle_managed: bool = False
