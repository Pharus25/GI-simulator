"""菲米尼的持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, FREMINET
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class FreminetState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = FREMINET
    source_id: CharacterId = FREMINET.character_id
    pers_time: bool = False
    skill_stacks: int = Field(default=0, strict=True, ge=0, le=4)
    stalking: bool = False
    a4_active: bool = False
    c4_stacks: int = Field(default=0, strict=True, ge=0, le=2)
    c6_stacks: int = Field(default=0, strict=True, ge=0, le=3)
    c4_c6_icd_active: bool = False
    battle_managed: bool = False


class FreminetInputs(StrictModel):
    spiritbreath_ready: bool | None = None
    # 按帧战斗：普攻出手时是否处于潜猎模式（霜寒 200%），缺省读命中时的状态。
    frost_stalking: bool | None = None
