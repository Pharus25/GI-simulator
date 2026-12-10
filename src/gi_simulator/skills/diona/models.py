"""迪奥娜的持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, DIONA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class DionaState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = DIONA
    source_id: CharacterId = DIONA.character_id
    burst_field_active: bool = False
    burst_level: int = Field(default=10, strict=True, ge=1, le=15)
    battle_managed: bool = False


class DionaInputs(StrictModel):
    hold: int | None = Field(default=None, strict=True, ge=0, le=1)
    weakspot: bool = False
