"""云堇的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field, field_validator
from gi_simulator.catalog.characters import CharacterIdentity, YUNJIN
from gi_simulator.catalog.references import CharacterId, CharacterMap
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import BURST_FLAG_MAX_STACKS


class YunjinState(OwnedCharacterState):
    """云堇状态。

    ``flag_active`` 表示「飞云旗阵」是否处于激活状态；
    ``flag_stacks`` 按角色 ID 记录各自剩余的飞云旗阵次数，0 或缺失表示未持有；
    ``burst_level`` 是施放破嶂见旌仪时的最终等级，飞云旗阵倍率按该等级读取。
    ``battle_managed`` 标记是否处于按帧战斗调度中。
    """

    owner: ClassVar[CharacterIdentity] = YUNJIN
    source_id: CharacterId = YUNJIN.character_id
    flag_active: bool = Field(default=False, strict=True)
    flag_stacks: CharacterMap[int] = Field(default_factory=dict)
    burst_level: int = Field(default=10, ge=1, le=15, strict=True)
    battle_managed: bool = Field(default=False, strict=True)

    @field_validator('flag_stacks')
    @classmethod
    def bounded_flag_stacks(cls, value):
        if any(type(v) is not int or not 0 <= v <= BURST_FLAG_MAX_STACKS for v in value.values()):
            raise ValueError(f'Flying Cloud Flag stacks must be integers from 0 to {BURST_FLAG_MAX_STACKS}')
        return value
