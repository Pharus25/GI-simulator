"""夜兰的持久状态；无时钟，到期与突破四计时由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, YELAN
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import C4_MAX_MARKS, C6_ARROWS, A4_MAX, A4_INITIAL, A4_PER_SECOND

# 突破四达到上限所需的整秒数。
A4_MAX_SECONDS = int(-(-(A4_MAX - A4_INITIAL) // A4_PER_SECOND))


class YelanState(OwnedCharacterState):
    """夜兰状态。

    ``breakthrough`` 默认为真（脱战五秒后获得）；战技命中后的 34% 概率由调用方或按帧战斗决定。
    ``burst_active`` 表示玄掷玲珑存在，``burst_level`` 为其最终等级；``a4_seconds`` 为已经过的整秒数。
    ``c2_ready`` 为二命 1.8 秒限频，``c4_marks`` 为四命标记次数，``mastermind_arrows`` 为六命剩余箭矢。
    """
    owner: ClassVar[CharacterIdentity] = YELAN
    source_id: CharacterId = YELAN.character_id
    breakthrough: bool = Field(default=True, strict=True)
    burst_active: bool = Field(default=False, strict=True)
    burst_level: int = Field(default=10, ge=1, le=15, strict=True)
    a4_seconds: int = Field(default=0, ge=0, le=A4_MAX_SECONDS, strict=True)
    c2_ready: bool = Field(default=True, strict=True)
    c4_marks: int = Field(default=0, ge=0, le=C4_MAX_MARKS, strict=True)
    mastermind_arrows: int = Field(default=0, ge=0, le=C6_ARROWS, strict=True)
