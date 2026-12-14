"""旅行者（岩）的持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, TRAVELERGEO
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class TravelerGeoState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = TRAVELERGEO
    source_id: CharacterId = TRAVELERGEO.character_id
    meteorites_active: int = Field(default=0, strict=True, ge=0, le=3)
    wall_active: bool = False
    c1_active: bool = False
    battle_managed: bool = False


class TravelerGeoInputs(StrictModel):
    no_meteorite: bool = False
    destroy_meteorite: bool = False
    burst_hits: int = Field(default=4, strict=True, ge=0, le=4)
    burst_enemies_hit: int = Field(default=1, strict=True, ge=0, le=5)
