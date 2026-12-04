"""安柏的持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import AMBER, CharacterIdentity
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class BunnyState(StrictModel):
    bunny_id: int = Field(strict=True, ge=1)
    talent_level: int = Field(default=10, strict=True, ge=1, le=15)


class AmberState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = AMBER
    source_id: CharacterId = AMBER.character_id
    a4_active: bool = False
    c6_active: bool = False
    bunnies: list[BunnyState] = Field(default_factory=list)
    next_bunny_id: int = Field(default=1, strict=True, ge=1)
    battle_managed: bool = False


class AmberInputs(StrictModel):
    hold: int | None = Field(default=None, strict=True, ge=0, le=1)
    weakspot: bool = False
    manual_explode: bool = False
