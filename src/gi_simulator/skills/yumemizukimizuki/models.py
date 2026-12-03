"""梦见月瑞希的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, YUMEMIZUKIMIZUKI
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import A1_MAX_EXTENSIONS, C4_TIMES


class YumemizukimizukiState(OwnedCharacterState):
    """梦见月瑞希状态。

    ``dreamdrifter_active`` 与 ``skill_level`` 描述梦浮状态（最终战技等级）；``a1_extensions`` 为本次梦浮已延长的次数，
    ``a1_ready`` / ``a4_ready`` 为突破一、突破四是否不在间隔中；``c1_mark`` 表示敌人处于二十三夜待，``c1_mastery``
    为施加时的元素精通；``c2_bonus`` 为进入梦浮时算出的二命元素伤害加成（百分点）。
    ``burst_level`` 为点心使用的最终爆发等级，``snack_pickup`` 表示点心是否被拾取，``c4_energy_left`` 为本次爆发剩余的四命回能次数。
    """
    owner: ClassVar[CharacterIdentity] = YUMEMIZUKIMIZUKI
    source_id: CharacterId = YUMEMIZUKIMIZUKI.character_id
    dreamdrifter_active: bool = Field(default=False, strict=True)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    a1_extensions: int = Field(default=0, ge=0, le=A1_MAX_EXTENSIONS, strict=True)
    a1_ready: bool = Field(default=True, strict=True)
    a4_ready: bool = Field(default=True, strict=True)
    c1_mark: bool = Field(default=False, strict=True)
    c1_mastery: float = Field(default=0.0, ge=0, allow_inf_nan=False)
    c2_bonus: float = Field(default=0.0, ge=0, allow_inf_nan=False)
    burst_level: int = Field(default=10, ge=1, le=15, strict=True)
    snack_pickup: bool = Field(default=True, strict=True)
    c4_energy_left: int = Field(default=0, ge=0, le=C4_TIMES, strict=True)
