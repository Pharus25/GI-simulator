"""凯亚的持久状态。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, KAEYA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class KaeyaState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = KAEYA
    source_id: CharacterId = KAEYA.character_id
    c4_ready: bool = Field(default=True, strict=True)
