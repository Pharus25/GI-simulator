"""Furina combat state data; independent of action execution."""
from typing import ClassVar, Literal
from gi_simulator.catalog.references import CharacterId
from pydantic import Field
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState
from gi_simulator.catalog.characters import CharacterIdentity, FURINA


class FurinaState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = FURINA
    source_id: CharacterId = FURINA.character_id
    alignment: Literal["ousia", "pneuma"] = "ousia"
    salon_active: bool = False
    skill_level: int = Field(default=10, ge=1, le=15)
    burst_active: bool = False
    burst_level: int = Field(default=10, ge=1, le=15)
    fanfare: float = Field(default=0, ge=0, le=400, allow_inf_nan=False)
    overflow: float = Field(default=0, ge=0, le=400, allow_inf_nan=False)
    c6_remaining: int = Field(default=0, ge=0, le=6, strict=True)
    c6_healing_duration: float = Field(default=0, ge=0, allow_inf_nan=False)
    passive_healing_active: bool = False
    # 按帧战斗（gcsim）：生命值变化转为气氛值有延迟并分批结算；为真时先计入 fanfare_pending，由适配器到点结算。
    defer_fanfare: bool = False
    fanfare_pending: float = Field(default=0, ge=0, allow_inf_nan=False)


class FurinaTriggers(StrictModel):
    arkhe_ready: bool | None = None
    c4_ready: bool | None = None
    c6_ready: bool | None = None
    # 沙龙成员发动攻击时正处于元素爆发动画（无敌帧）中的当前场上角色：不扣血，但仍计入增伤人数（gcsim 同）。
    iframe_id: CharacterId | None = None
    # 按帧战斗：沙龙成员已在发动攻击时扣血（salon_drained），命中时按发动时的满足条件人数（salon_count）增伤。
    salon_drained: bool = False
    salon_count: int | None = Field(default=None, ge=0, le=4, strict=True)
    # 按帧战斗：出手（沙龙成员发动攻击、施放战技/爆发/下落攻击）时的生命值上限，命中时的基础伤害按它计算；缺省读命中时的。
    cast_hp: float | None = Field(default=None, gt=0, allow_inf_nan=False)
