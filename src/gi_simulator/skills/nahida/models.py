"""纳西妲的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, NAHIDA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import C6_MAX


class NahidaState(OwnedCharacterState):
    """纳西妲状态。

    ``seed``：敌人处于蕴种印；``seed_pending``：本帧战技命中刚施加、尚未生效（按帧战斗）；``skill_level``：施放战技时的最终等级。``karma_ready``：灭净三业触发间隔就绪。
    ``shrine`` / ``burst_level``：摩耶之殿与施放时的爆发等级；``pyro`` / ``electro`` / ``hydro``：施放时计入的
    元素角色数（0~2）。``a1_mastery``：突破一给当前场上角色的元素精通（施放时计算）。
    ``c6_active`` / ``c6_count`` / ``c6_ready``：六命窗口、次数与 0.2 秒限频。
    """
    owner: ClassVar[CharacterIdentity] = NAHIDA
    source_id: CharacterId = NAHIDA.character_id
    seed: bool = Field(default=False, strict=True)
    seed_pending: bool = Field(default=False, strict=True)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    karma_ready: bool = Field(default=True, strict=True)
    shrine: bool = Field(default=False, strict=True)
    burst_level: int = Field(default=10, ge=1, le=15, strict=True)
    pyro: int = Field(default=0, ge=0, le=2, strict=True)
    electro: int = Field(default=0, ge=0, le=2, strict=True)
    hydro: int = Field(default=0, ge=0, le=2, strict=True)
    a1_mastery: float = Field(default=0, ge=0, allow_inf_nan=False)
    c6_active: bool = Field(default=False, strict=True)
    c6_count: int = Field(default=0, ge=0, le=C6_MAX, strict=True)
    c6_ready: bool = Field(default=True, strict=True)
