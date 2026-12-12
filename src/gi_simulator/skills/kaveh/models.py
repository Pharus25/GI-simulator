"""卡维的持久状态。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, KAVEH
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class KavehState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = KAVEH
    source_id: CharacterId = KAVEH.character_id
    # 繁绘隅穹是否存在；显式接口施放爆发时开启，由调用方用 expire_kaveh 结束。
    burst_active: bool = False
    burst_level: int = Field(default=10, strict=True, ge=1, le=15)
    # 突破四「工艺家的奇想」层数。
    mastery_stacks: int = Field(default=0, strict=True, ge=0, le=4)
    battle_managed: bool = False
