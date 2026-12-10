"""阿贝多的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import ALBEDO, CharacterIdentity
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class AlbedoState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = ALBEDO
    source_id: CharacterId = ALBEDO.character_id
    isotoma_active: bool = False
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    blossom_ready: bool = True
    # 突破一敌人生命值低于 50%：无敌人血量模型，由调用方显式声明（默认 False，同 gcsim 非按血量模式）。
    a1_enemy_below_half: bool = False
    # 二命：生灭计数层数（至多 4 层，共用 30 秒）；施放爆发时清零并记录至 c2_burst_stacks。
    c2_stacks: int = Field(default=0, ge=0, le=4, strict=True)
    c2_burst_stacks: int = Field(default=0, ge=0, le=4, strict=True)
    # 二命附加基础伤害（按帧战斗对齐 gcsim 在第 0 帧与第 75 帧分别读取防御力；None 时实时计算）。
    c2_flat_damage: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    # 显式接口六命的结晶护盾状态（按帧战斗直接查询护盾系统与月笼）。
    c6_crystallize_shield: bool = False
    # 按帧战斗置位：爆发的突破四与生灭之花延后至第 75 帧结算；四命与六命改由适配器按 18 帧周期施加 1 秒效果。
    battle_managed: bool = Field(default=False, strict=True)
