"""九条裟罗的持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, KUJOUSARA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from gi_simulator.models.base import StrictModel


class KujousaraState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = KUJOUSARA
    source_id: CharacterId = KUJOUSARA.character_id
    cover_active: bool = False
    skill_level: int = Field(default=10, strict=True, ge=1, le=15)
    battle_managed: bool = False


class KujousaraInputs(StrictModel):
    in_aoe: bool = True
    trigger_a4: bool = True
    trigger_c1: bool = True
