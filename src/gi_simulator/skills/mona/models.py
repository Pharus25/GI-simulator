"""莫娜的持久状态与逐段命中输入；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, MONA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class MonaState(OwnedCharacterState):
    """莫娜状态。

    - ``bubble``：敌人是否处于星命定轨「泡影」状态。
    - ``omen``：敌人是否处于「星异」状态。
    - ``omen_level``：本次星命定轨的最终爆发等级（决定星异增伤与持续时间）。
    - ``c6_stacks``：六命「厄运的修辞」层数（0～3，每层重击增伤 +60%）。
    """
    owner: ClassVar[CharacterIdentity] = MONA
    source_id: CharacterId = MONA.character_id
    bubble: bool = Field(default=False, strict=True)
    omen: bool = Field(default=False, strict=True)
    omen_level: int = Field(default=10, strict=True, ge=1, le=15)
    c6_stacks: int = Field(default=0, strict=True, ge=0, le=3)


class MonaHitInputs(StrictModel):
    """逐段命中上下文：按帧战斗用于传递命中前冻结状态与一命 1 帧延迟。"""
    frozen_before: bool | None = None
    defer_c1: bool = False
