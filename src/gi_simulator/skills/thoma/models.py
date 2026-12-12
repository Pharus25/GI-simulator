"""托马的持久状态。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, THOMA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class ThomaState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = THOMA
    source_id: CharacterId = THOMA.character_id
    burst_active: bool = Field(default=False, strict=True)
    burst_level: int = Field(default=10, ge=1, le=15, strict=True)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    a1_stacks: int = Field(default=0, ge=0, le=5, strict=True)
    # 显式接口下记录当前护盾吸收量用于叠加；按帧战斗由 ShieldSystem 维护真实余量。
    shield_absorption: float = Field(default=0.0, ge=0.0, allow_inf_nan=False)
    # 按帧战斗置位：护盾与四命回能由适配器在指定帧单独调度。
    defer_shield: bool = Field(default=False, strict=True)
