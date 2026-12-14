"""旅行者（雷）的持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, TRAVELERELECTRO
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class TravelerElectroState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = TRAVELERELECTRO
    source_id: CharacterId = TRAVELERELECTRO.character_id
    skill_level: int = Field(default=10, strict=True, ge=1, le=15)
    amulets: int = Field(default=0, strict=True, ge=0, le=3)
    max_amulets: int = Field(default=2, strict=True, ge=0, le=3)
    burst_active: bool = False
    burst_level: int = Field(default=10, strict=True, ge=1, le=15)
    c6_hits: int = Field(default=0, strict=True, ge=0, le=2)
    c6_pending_energy: bool = False
    battle_managed: bool = False


class TravelerElectroInputs(StrictModel):
    skill_hit: bool = True
    pickup_amulets: bool = False
    collector_index: int | None = Field(default=None, strict=True, ge=0, le=3)
