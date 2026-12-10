"""爱诺的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, AINO
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class AinoState(OwnedCharacterState):
    """爱诺状态。

    ``duck_active`` / ``burst_level``：对点水冷域持续中，以及施放时的元素爆发最终等级（水弹按它计算）。
    ``c1_active`` / ``c6_active``：一命、六命窗口。``c2_ready`` / ``c4_ready``：二命、四命限频。
    """
    owner: ClassVar[CharacterIdentity] = AINO
    source_id: CharacterId = AINO.character_id
    duck_active: bool = Field(default=False, strict=True)
    burst_level: int = Field(default=10, ge=1, le=15, strict=True)
    c1_active: bool = Field(default=False, strict=True)
    c6_active: bool = Field(default=False, strict=True)
    c2_ready: bool = Field(default=True, strict=True)
    c4_ready: bool = Field(default=True, strict=True)
