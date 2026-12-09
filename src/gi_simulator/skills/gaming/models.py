"""嘉明的持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, GAMING
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class GamingState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = GAMING
    source_id: CharacterId = GAMING.character_id
    skill_airborne: bool = False
    burst_active: bool = False
    man_chai_active: bool = False
    a1_active: bool = False
    c2_active: bool = False
    c4_icd_active: bool = False
    skill_level: int = Field(default=10, strict=True, ge=1, le=15)
    battle_managed: bool = False
