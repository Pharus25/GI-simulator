"""珊瑚宫心海的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, SANGONOMIYAKOKOMI
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class KokomiState(OwnedCharacterState):
    """珊瑚宫心海状态。

    ``jellyfish_active`` / ``jellyfish_level``：化海月在场及召唤时的战技最终等级；
    ``garment_active`` / ``garment_level``：仪来羽衣持续中及施放时的爆发最终等级。
    """
    owner: ClassVar[CharacterIdentity] = SANGONOMIYAKOKOMI
    source_id: CharacterId = SANGONOMIYAKOKOMI.character_id
    jellyfish_active: bool = Field(default=False, strict=True)
    jellyfish_level: int = Field(default=10, ge=1, le=15, strict=True)
    garment_active: bool = Field(default=False, strict=True)
    garment_level: int = Field(default=10, ge=1, le=15, strict=True)
