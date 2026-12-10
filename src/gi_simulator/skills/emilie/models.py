"""艾梅莉埃的持久状态与显式输入；无时钟，计时由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, EMILIE
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import BURST_LEVEL, CASE_MAX_LEVEL, C6_SCENTS


class EmilieState(OwnedCharacterState):
    """``case_level``：场上柔灯之匣的品阶（0 为不存在，3 为香氛演绎的三阶）。``stored_level``：三阶期间收存的柔灯之匣
    品阶（0 为未收存）。``scents``：香韵数量。``c1_ready``：一命 2.9 秒限频。``trace`` / ``trace_scents``：六命香迹留驻
    及其已产生的香韵数。"""
    owner: ClassVar[CharacterIdentity] = EMILIE
    source_id: CharacterId = EMILIE.character_id
    case_level: int = Field(default=0, strict=True, ge=0, le=BURST_LEVEL)
    stored_level: int = Field(default=0, strict=True, ge=0, le=CASE_MAX_LEVEL)
    scents: int = Field(default=0, strict=True, ge=0)
    c1_ready: bool = Field(default=True, strict=True)
    trace: bool = Field(default=False, strict=True)
    trace_scents: int = Field(default=0, strict=True, ge=0, le=C6_SCENTS - 1)


class EmilieInputs(StrictModel):
    """``trace_ready``：六命香迹留驻不在 12 秒限频中（显式接口由调用方确认，按帧战斗自动填写）。"""
    trace_ready: bool = Field(default=True, strict=True)


class EmilieHitInputs(StrictModel):
    """``target_burning``：本次命中前敌人是否处于燃烧状态（突破四）；``None`` 时改读 ``HitContext.enemy_auras``。"""
    target_burning: bool | None = None
