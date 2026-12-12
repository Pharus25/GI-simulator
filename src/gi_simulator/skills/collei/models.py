"""柯莱的持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import COLLEI, CharacterIdentity
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class ColleiState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = COLLEI
    source_id: CharacterId = COLLEI.character_id
    skill_window_active: bool = False
    sprout_active: bool = False
    sprout_should_proc: bool = False
    sprout_should_extend: bool = False
    sprout_extended: bool = False
    burst_active: bool = False
    burst_extend_count: int = Field(default=0, strict=True, ge=0, le=3)
    battle_managed: bool = False


class ColleiInputs(StrictModel):
    hold: int | None = Field(default=None, strict=True, ge=0, le=1)
