"""Furina combat state data; independent of action execution."""
from typing import ClassVar, Literal
from gi_simulator.catalog.references import CharacterId
from pydantic import Field
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState
from gi_simulator.catalog.characters import CharacterIdentity, FURINA


class FurinaState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = FURINA
    source_id: CharacterId = FURINA.character_id
    alignment: Literal["ousia", "pneuma"] = "ousia"
    salon_active: bool = False
    skill_level: int = Field(default=10, ge=1, le=15)
    burst_active: bool = False
    burst_level: int = Field(default=10, ge=1, le=15)
    fanfare: float = Field(default=0, ge=0, le=400, allow_inf_nan=False)
    overflow: float = Field(default=0, ge=0, le=400, allow_inf_nan=False)
    c6_remaining: int = Field(default=0, ge=0, le=6, strict=True)
    c6_healing_duration: float = Field(default=0, ge=0, allow_inf_nan=False)
    passive_healing_active: bool = False


class FurinaTriggers(StrictModel):
    arkhe_ready: bool | None = None
    c4_ready: bool | None = None
    c6_ready: bool | None = None
