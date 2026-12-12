"""五郎的持久状态。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, GOROU
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class GorouState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = GOROU
    source_id: CharacterId = GOROU.character_id
    war_banner_active: bool = False
    glory_active: bool = False
    field_skill_level: int = Field(default=10, strict=True, ge=1, le=15)
    field_geo_count: int = Field(default=1, strict=True, ge=1, le=4)
    a1_active: bool = False
    c2_extensions: int = Field(default=0, strict=True, ge=0, le=3)
    c4_heal_def: float = Field(default=0.0, ge=0.0)
    c6_geo_count: int = Field(default=0, strict=True, ge=0, le=4)
    battle_managed: bool = False
