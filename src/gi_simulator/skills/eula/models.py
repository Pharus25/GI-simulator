"""优菈的持久状态与逐段输入；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, EULA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class EulaState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = EULA
    source_id: CharacterId = EULA.character_id
    # 冷酷之心（0～2 层，每层 +30% 防御力，持续 18 秒）及点按获取的 0.3 秒间隔就绪标记。
    grimheart_stacks: int = Field(default=0, ge=0, le=2, strict=True)
    grimheart_icd_ready: bool = True
    # 光降之剑充能状态、已积蓄层数（0～30）、施放爆发时确定的最终等级、0.1 秒叠层间隔就绪标记。
    lightfall_active: bool = False
    lightfall_stacks: int = Field(default=0, ge=0, le=30, strict=True)
    lightfall_level: int = Field(default=10, ge=1, le=15, strict=True)
    lightfall_stack_ready: bool = True
    # 本次引爆光降之剑使用的层数（供 before_hit 按层数附加倍率伤害）。
    lightfall_detonate_stacks: int = Field(default=0, ge=0, le=30, strict=True)
    # 四命敌人生命值低于 50%：无敌人血量模型，由调用方显式声明（默认 False，同 gcsim 非按血量模式）。
    c4_enemy_below_half: bool = False
    # 按帧战斗置位：光降之剑延后至第 117 帧激活、第 565 帧或退场触发并于 35 帧后引爆；突破四冷却重置交由适配器。
    battle_managed: bool = Field(default=False, strict=True)


class EulaHitInputs(StrictModel):
    # 六命：本次命中为光降之剑积蓄能量时，是否触发 50% 概率额外获得 1 层。
    c6_extra_stack: bool = False
