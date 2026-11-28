"""茜特菈莉的持久状态；无时钟，到期与夜魂值消耗由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field, model_validator
from gi_simulator.catalog.characters import CharacterIdentity, CITLALI
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import C6_MAX_STACKS

# 夜魂值上限（上游 combat2 param9）；validation.py 核对。
NIGHTSOUL_MAX = 100
MAX_BLADES = 99  # 星刃只设合理上限；施放战技刷新为十层，反应每次追加三层。


class CitlaliState(OwnedCharacterState):
    """茜特菈莉状态。

    ``blessing`` 表示伊兹帕帕存在（夜魂加持），``opal_fire`` 表示白燧状态。
    ``skill_level`` 是召唤伊兹帕帕的战技最终等级，霜陨风暴按该等级计算。
    ``a1_ready`` / ``c1_ready`` / ``c4_ready`` 为各自八秒限频；调用方或按帧适配器在到期时恢复。
    ``shield_active`` 与 ``shield_absorption`` 记录护盾存在与基础吸收量；按帧战斗中护盾被击破时随之结束。
    """
    owner: ClassVar[CharacterIdentity] = CITLALI
    source_id: CharacterId = CITLALI.character_id
    nightsoul: float = Field(default=0, ge=0, le=NIGHTSOUL_MAX, allow_inf_nan=False)
    blessing: bool = Field(default=False, strict=True)
    opal_fire: bool = Field(default=False, strict=True)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    shield_active: bool = Field(default=False, strict=True)
    shield_absorption: float = Field(default=0, ge=0, allow_inf_nan=False)
    a1_ready: bool = Field(default=True, strict=True)
    stellar_blades: int = Field(default=0, ge=0, le=MAX_BLADES, strict=True)
    c1_ready: bool = Field(default=True, strict=True)
    c4_ready: bool = Field(default=True, strict=True)
    c6_stacks: float = Field(default=0, ge=0, le=C6_MAX_STACKS, allow_inf_nan=False)
    # 按帧战斗置位：白曜护盾不随伊兹帕帕展开，由适配器在战技第 37 帧单独展开。
    defer_shield: bool = Field(default=False, strict=True)

    @model_validator(mode='after')
    def opal_needs_blessing(self):
        if self.opal_fire and not self.blessing:
            raise ValueError('Opal Fire requires Itzpapa (Nightsoul Blessing)')
        return self
