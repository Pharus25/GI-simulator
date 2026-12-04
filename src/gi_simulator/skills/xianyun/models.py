"""闲云：持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, XIANYUN
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from gi_simulator.models.base import StrictModel


class XianyunState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = XIANYUN
    source_id: CharacterId = XIANYUN.character_id

    battle_managed: bool = False
    skill_state_active: bool = False
    skill_counter: int = Field(default=0, strict=True, ge=0, le=3)
    skill_enemies_hit: bool = False
    skill_was_c6: bool = False
    a1_stacks: int = Field(default=0, strict=True, ge=0)
    burst_active: bool = False
    burst_level: int = Field(default=10, strict=True, ge=1, le=15)
    adeptal_assist_stacks: int = Field(default=0, strict=True, ge=0, le=8)
    a4_atk: float | None = Field(default=None, ge=0)
    a4_ready: bool = True
    c2_active: bool = False
    c4_ready: bool = True
    c6_charges: int = Field(default=0, strict=True, ge=0, le=8)


class XianyunInputs(StrictModel):
    driftcloud_hits: int = Field(default=1, strict=True, ge=1)


def adeptal_airborne(world) -> bool:
    """闲云的仙力助推（gcsim ``XianyunAirborneBuff``）是否仍在：爆发持续中且还有助推次数。
    供其他角色（如魈的下落攻击帧）判定，不依赖闲云是否在场。"""
    from gi_simulator.catalog.characters import XIANYUN
    state = world.character_states.get(XIANYUN.character_id)
    return isinstance(state, XianyunState) and state.burst_active and state.adeptal_assist_stacks > 0
