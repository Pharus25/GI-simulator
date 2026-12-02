"""迪卢克的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, DILUC
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import SKILL_CASTS, C2_MAX_STACKS, C6_HITS


class DilucState(OwnedCharacterState):
    """迪卢克状态。

    ``skill_stage`` 为下一次逆焰之刃的段数下标（0～2，连续施放窗口到期回到 0）；``infusion`` 为黎明的火元素附魔；
    ``c1_enemy_above_half`` 由调用方声明敌人生命值高于 50%（一命）；``c2_stacks`` 与 ``c2_ready`` 为二命层数与
    1.5 秒间隔；``c4_active`` 为四命的逆焰之刃增伤窗口；``c6_hits`` 为六命剩余的普攻次数；``last_normal`` 为按帧
    战斗记录的上一动作是否为普通攻击（六命攻速，gcsim 按施放时的角色状态判断）；``skill_keeps_combo`` 在初始化时按
    命座设置（六命：逆焰之刃不重置普攻段数）。
    """
    owner: ClassVar[CharacterIdentity] = DILUC
    source_id: CharacterId = DILUC.character_id
    skill_stage: int = Field(default=0, ge=0, lt=SKILL_CASTS, strict=True)
    infusion: bool = Field(default=False, strict=True)
    c1_enemy_above_half: bool = Field(default=False, strict=True)
    c2_stacks: int = Field(default=0, ge=0, le=C2_MAX_STACKS, strict=True)
    c2_ready: bool = Field(default=True, strict=True)
    c4_active: bool = Field(default=False, strict=True)
    c6_hits: int = Field(default=0, ge=0, le=C6_HITS, strict=True)
    last_normal: bool = Field(default=False, strict=True)
    skill_keeps_combo: bool = Field(default=False, strict=True)
