"""迪希雅的持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, DEHYA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class DehyaState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = DEHYA
    source_id: CharacterId = DEHYA.character_id

    field_active: bool = False
    has_recast_skill: bool = False
    field_icd_ready: bool = True
    has_c2_damage_buff: bool = False
    skill_level: int = Field(default=10, strict=True, ge=1, le=15)
    burst_level: int = Field(default=10, strict=True, ge=1, le=15)
    burst_active: bool = False
    kick_active: bool = False
    jump_kick_window: bool = False
    burst_counter: int = Field(default=0, strict=True, ge=0)
    c6_stacks: int = Field(default=0, strict=True, ge=0, le=4)
    c4_ready: bool = True
    c6_ready: bool = True
    a1_reduction_active: bool = False
    a1_reduction_ready: bool = True
    a4_ready: bool = True
    redmanes_blood: float = Field(default=0.0, ge=0.0)
    battle_managed: bool = False


class DehyaInputs(StrictModel):
    external_hit: bool = False
