"""可莉的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, KLEE
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class KleeState(OwnedCharacterState):
    """可莉状态。

    - ``spark``：突破一「砰砰礼物」的爆裂火花是否激活（下次重击消耗并使伤害 +50%）。
    - ``burst_active``：「轰轰火花」是否处于持续期间（退场或到期后清除）。
    - ``a4_ready``：突破四「火花无限」0.6 秒冷却是否就绪。
    """
    owner: ClassVar[CharacterIdentity] = KLEE
    source_id: CharacterId = KLEE.character_id
    spark: bool = Field(default=False, strict=True)
    burst_active: bool = Field(default=False, strict=True)
    a4_ready: bool = Field(default=True, strict=True)
