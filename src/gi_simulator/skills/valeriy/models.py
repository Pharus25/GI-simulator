"""瓦列里的持久状态与显式输入。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, VALERIY
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState

Radiance = Literal['none', 'stellar_conduct', 'stellar_swirl']


class ValeriyState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = VALERIY
    source_id: CharacterId = VALERIY.character_id

    impact_momentum: float = Field(default=0.0, ge=0.0, le=130.0)
    directive_stacks: int = Field(default=0, strict=True, ge=0, le=15)
    directive_level: int = Field(default=10, strict=True, ge=1, le=15)
    directive_consumed: float = Field(default=0.0, ge=0.0, le=130.0)
    pending_directive_consumed: float = Field(default=0.0, ge=0.0, le=130.0)
    shield_active: bool = False
    skill_level: int = Field(default=10, strict=True, ge=1, le=15)
    burst_active: bool = False
    a1_gained: float = Field(default=0.0, ge=0.0, le=104.0)
    c1_first_skill_used: bool = False
    c1_ready: bool = True
    c2_overflow_converted: float = Field(default=0.0, ge=0.0, le=20.0)
    c6_debuff_active: bool = False
    na_to_mortar_active: bool = False
    radiance: Radiance = 'none'


class ValeriyInputs(StrictModel):
    """显式接口下的可选门控：默认按状态自动判断。"""
    force_normal_charged: bool = False
