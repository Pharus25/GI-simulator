"""菲谢尔的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, FISCHL
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class FischlState(OwnedCharacterState):
    """``oz``：奥兹在场；``oz_level``：召唤奥兹时战技的最终等级（奥兹攻击读取）。"""
    owner: ClassVar[CharacterIdentity] = FISCHL
    source_id: CharacterId = FISCHL.character_id
    oz: bool = Field(default=False, strict=True)
    oz_level: int = Field(default=10, ge=1, le=15, strict=True)
