"""艾尔海森的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, ALHAITHAM
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class AlhaithamState(OwnedCharacterState):
    """艾尔海森状态。

    ``mirrors``：持有的琢光镜数量；``burst_mirrors``：本次爆发 2 秒后将产生的琢光镜数量（施放时确定）；
    ``c2_slot``：二命下一层占用的位置（四层独立计时，循环使用）；``c6``：六命暴击加成生效中。
    """
    owner: ClassVar[CharacterIdentity] = ALHAITHAM
    source_id: CharacterId = ALHAITHAM.character_id
    mirrors: int = Field(default=0, strict=True, ge=0, le=3)
    burst_mirrors: int = Field(default=0, strict=True, ge=0, le=3)
    c2_slot: int = Field(default=0, strict=True, ge=0, le=3)
    c6: bool = Field(default=False, strict=True)
