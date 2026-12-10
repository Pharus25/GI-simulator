"""甘雨的持久状态与显式输入；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, GANYU
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class GanyuState(OwnedCharacterState):
    """``a1``：唯此一心窗口；``burst`` / ``burst_level`` / ``shards``：冰灵珠、施放时的爆发等级与已落下冰棱数；
    ``c4_stacks``：四命层数；``c6``：六命免蓄力；
    ``a1_shot`` / ``c1_pending``：本次霜华矢是否享受唯此一心、是否还能触发一命回能。"""
    owner: ClassVar[CharacterIdentity] = GANYU
    source_id: CharacterId = GANYU.character_id
    a1: bool = Field(default=False, strict=True)
    burst: bool = Field(default=False, strict=True)
    burst_level: int = Field(default=10, ge=1, le=15, strict=True)
    shards: int = Field(default=0, ge=0, strict=True)
    c4_stacks: int = Field(default=0, ge=0, le=5, strict=True)
    c6: bool = Field(default=False, strict=True)
    a1_shot: bool = Field(default=False, strict=True)
    c1_pending: bool = Field(default=False, strict=True)


