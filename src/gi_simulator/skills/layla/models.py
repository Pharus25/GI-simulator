"""莱依拉的持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, LAYLA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class LaylaState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = LAYLA
    source_id: CharacterId = LAYLA.character_id
    night_stars: int = Field(default=0, strict=True, ge=0, le=4)
    a1_stacks: int = Field(default=0, strict=True, ge=0, le=4)
    shooting_stars: bool = False
    shield_active: bool = False
    battle_managed: bool = False


class LaylaInputs(StrictModel):
    defer_shield: bool = False
    shooting_star_hp: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    burst_cast_hp: float | None = Field(default=None, ge=0, allow_inf_nan=False)
