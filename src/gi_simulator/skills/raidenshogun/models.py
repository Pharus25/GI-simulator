"""雷电将军的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, RAIDENSHOGUN
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import MAX_RESOLVE, ISSHIN_RESTORE_MAX, C6_MAX


class RaidenShogunState(OwnedCharacterState):
    """雷电将军状态。

    ``eye_active`` / ``skill_level``：雷罚恶曜之眼生效，以及施放战技时的最终等级；``eye_ready``：0.9 秒协同攻击限频。
    ``resolve``：诸愿百眼之轮的愿力。``isshin`` / ``burst_level`` / ``consumed``：梦想一心、施放时的爆发等级与消耗的愿力。
    ``restores`` / ``restore_ready``：梦想一心回能次数与 1 秒限频；``c6_count`` / ``c6_ready``：六命次数与限频；``c6_pending``：本次命中触发的冷却缩短尚待按帧适配器执行。
    """
    owner: ClassVar[CharacterIdentity] = RAIDENSHOGUN
    source_id: CharacterId = RAIDENSHOGUN.character_id
    eye_active: bool = Field(default=False, strict=True)
    eye_ready: bool = Field(default=True, strict=True)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    resolve: float = Field(default=0, ge=0, le=MAX_RESOLVE, allow_inf_nan=False)
    isshin: bool = Field(default=False, strict=True)
    burst_level: int = Field(default=10, ge=1, le=15, strict=True)
    consumed: float = Field(default=0, ge=0, le=MAX_RESOLVE, allow_inf_nan=False)
    restores: int = Field(default=0, ge=0, le=ISSHIN_RESTORE_MAX, strict=True)
    restore_ready: bool = Field(default=True, strict=True)
    c6_count: int = Field(default=0, ge=0, le=C6_MAX, strict=True)
    c6_ready: bool = Field(default=True, strict=True)
    c6_pending: bool = Field(default=False, strict=True)
