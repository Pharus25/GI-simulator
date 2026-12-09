"""辛焱的持久状态。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, XINYAN
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class XinyanState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = XINYAN
    source_id: CharacterId = XINYAN.character_id
    shield_active: bool = False
    shield_level: int = Field(default=0, strict=True, ge=0, le=3)
    c1_active: bool = False
    c1_icd_ready: bool = True
    battle_managed: bool = False
