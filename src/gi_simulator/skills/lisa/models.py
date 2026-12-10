"""丽莎的持久状态。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, LISA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import MAX_CONDUCTIVE_STACKS


class LisaState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = LISA
    source_id: CharacterId = LISA.character_id
    conductive_stacks: int = Field(default=0, strict=True, ge=0, le=MAX_CONDUCTIVE_STACKS)
    battle_managed: bool = False
