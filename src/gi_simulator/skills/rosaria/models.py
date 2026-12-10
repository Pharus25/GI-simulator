"""罗莎莉亚的持久状态。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, ROSARIA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class RosariaState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = ROSARIA
    source_id: CharacterId = ROSARIA.character_id
    a1_active: bool = False
    a4_active: bool = False
    a4_crit_rate: float = Field(default=0.0, ge=0.0, le=15.0)
    c1_dmg_active: bool = False
    c1_speed_active: bool = False
    a1_skill_ready: bool = False
    c4_skill_ready: bool = False
    c6_active: bool = False
