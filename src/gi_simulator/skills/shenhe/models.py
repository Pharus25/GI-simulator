"""申鹤的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field, field_validator
from gi_simulator.catalog.characters import CharacterIdentity, SHENHE
from gi_simulator.catalog.references import CharacterId, CharacterMap
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import C4_MAX_STACKS

# 长按施加的冰翎次数上限（上游 combat2 param7）；validation.py 核对。
MAX_QUILL_STACKS = 7


class ShenheState(OwnedCharacterState):
    """申鹤状态。

    ``quill`` 按角色 ID 记录各自剩余的冰翎次数，0 或缺失表示未持有；
    ``quill_level`` 是施加冰翎的战技最终等级，冰翎倍率按该等级读取。
    ``field_active`` 表示箓灵领域存在。``c4_stacks`` 为霜霄诀层数，
    ``c4_pending`` 为本次施放战技时清除、待用于该次战技伤害的层数。
    """
    owner: ClassVar[CharacterIdentity] = SHENHE
    source_id: CharacterId = SHENHE.character_id
    quill: CharacterMap[int] = Field(default_factory=dict)
    quill_level: int = Field(default=10, ge=1, le=15, strict=True)
    field_active: bool = Field(default=False, strict=True)
    c4_stacks: int = Field(default=0, ge=0, le=C4_MAX_STACKS, strict=True)
    c4_pending: int = Field(default=0, ge=0, le=C4_MAX_STACKS, strict=True)

    @field_validator('quill')
    @classmethod
    def bounded_quill(cls, value):
        if any(type(v) is not int or not 0 <= v <= MAX_QUILL_STACKS for v in value.values()):
            raise ValueError(f'Icy Quill stacks must be integers from 0 to {MAX_QUILL_STACKS}')
        return value
