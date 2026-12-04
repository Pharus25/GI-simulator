"""芭芭拉的持久状态。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, BARBARA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import A4_MAX_EXTENSIONS


class BarbaraState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = BARBARA
    source_id: CharacterId = BARBARA.character_id
    melody_loop_active: bool = False
    skill_level: int = Field(default=10, strict=True, ge=1, le=15)
    a4_extensions: int = Field(default=0, strict=True, ge=0, le=A4_MAX_EXTENSIONS)
