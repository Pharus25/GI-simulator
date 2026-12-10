"""埃洛伊的持久状态与逐段输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import ALOY, CharacterIdentity
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import A4_MAX_STACKS, COIL_MAX_STORED


class AloyState(OwnedCharacterState):
    """埃洛伊的战斗状态：线圈层数与获取冷却、冰驰状态与战技等级、突破四层数。"""
    owner: ClassVar[CharacterIdentity] = ALOY
    source_id: CharacterId = ALOY.character_id
    coils: int = Field(default=0, strict=True, ge=0, le=COIL_MAX_STORED)
    coil_icd_ready: bool = True
    rushing_ice_active: bool = False
    skill_level: int | None = Field(default=None, strict=True, ge=1, le=15)
    a4_stacks: int = Field(default=0, strict=True, ge=0, le=A4_MAX_STACKS)


class AloyHitInputs(StrictModel):
    """埃洛伊逐段显式输入：按帧战斗在放箭锁面板帧采样冰驰状态；None 时按当前状态判断。"""
    rushing_ice: bool | None = None
