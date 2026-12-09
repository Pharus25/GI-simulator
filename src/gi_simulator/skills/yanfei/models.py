"""烟绯：持久状态与显式输入模型。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, YANFEI
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class YanfeiState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = YANFEI
    source_id: CharacterId = YANFEI.character_id
    seal_count: int = Field(default=0, strict=True, ge=0, le=4)
    a1_stacks: int = Field(default=0, strict=True, ge=0, le=4)
    burst_active: bool = False
    burst_level: int = Field(default=10, strict=True, ge=1, le=15)
    battle_managed: bool = False


class YanfeiInputs(StrictModel):
    """动作级显式输入：二命敌人生命值低于 50% 条件。"""
    enemy_below_half_hp: bool = False
