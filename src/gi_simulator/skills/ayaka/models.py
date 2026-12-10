"""神里绫华的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, KAMISATOAYAKA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class AyakaState(OwnedCharacterState):
    """神里绫华状态。

    ``infusion`` 表示霰步的冰元素附魔仍在持续；``frostflake_active`` 表示霜见雪关扉存在，
    ``frostflake_level`` 是施放时的爆发最终等级（切割与绽放按该等级结算）。
    ``c6_ready`` 表示持有六命「薄冰舞踏」（六命时初始持有）；``c6_clearing`` 表示重击已命中、
    薄冰舞踏将在零点五秒后清除。
    """
    owner: ClassVar[CharacterIdentity] = KAMISATOAYAKA
    source_id: CharacterId = KAMISATOAYAKA.character_id
    infusion: bool = Field(default=False, strict=True)
    frostflake_active: bool = Field(default=False, strict=True)
    frostflake_level: int = Field(default=10, ge=1, le=15, strict=True)
    c6_ready: bool | None = Field(default=None, strict=True)
    c6_clearing: bool = Field(default=False, strict=True)
