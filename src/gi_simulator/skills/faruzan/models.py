"""珐露珊的持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, FARUZAN
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class FaruzanState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = FARUZAN
    source_id: CharacterId = FARUZAN.character_id
    manifest_gale_charges: int = Field(default=0, strict=True, ge=0, le=2)
    skill_level: int = Field(default=10, strict=True, ge=1, le=15)
    burst_level: int = Field(default=10, strict=True, ge=1, le=15)
    a4_ready: bool = True
    c6_ready: bool = True
    battle_managed: bool = False


class FaruzanInputs(StrictModel):
    prayerful_wind_active: bool | None = None
    consume_manifest_gale: bool = True
