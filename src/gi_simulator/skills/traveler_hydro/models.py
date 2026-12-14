"""旅行者（水）的持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, TRAVELERHYDRO
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class TravelerHydroState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = TRAVELERHYDRO
    source_id: CharacterId = TRAVELERHYDRO.character_id
    droplets: int = Field(default=0, strict=True, ge=0)
    a4_bonus: float = Field(default=0.0, ge=0.0)
    battle_managed: bool = False


class TravelerHydroInputs(StrictModel):
    dewdrop_flat_bonus: float = Field(default=0.0, ge=0.0)
    dewdrop_hit_bonuses: list[float] = Field(default_factory=list)
    pickup_droplets: int = Field(default=0, strict=True, ge=0)
