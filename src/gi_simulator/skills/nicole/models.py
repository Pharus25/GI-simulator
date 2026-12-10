"""尼可的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field, field_validator
from gi_simulator.catalog.characters import CharacterIdentity, NICOLE
from gi_simulator.catalog.references import CharacterId, CharacterMap
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import C4_STACKS

# 每次进入默观颂祷后奥迹造影的次数上限（上游 combat3 param3）；validation.py 核对。
MAX_PROJECTIONS = 4


class NicoleState(OwnedCharacterState):
    """尼可状态。

    ``kenosis_active``：全队持有虚己之赐；``kenosis_attack`` 为施放战技时算出的攻击力加成（已封顶）。
    ``theosis`` 是持有圣祝之引的角色 ID；``theosis_pending`` 是本次命中前刚升变、攻击力加成从下一次命中起
    生效的角色（gcsim 在命中前已锁定本次面板）。``burst_active`` 表示默观颂祷模式，``burst_level`` 为施放时的
    爆发最终等级，``projections`` 为本次模式已触发的奥迹造影次数；``projection_ready`` / ``c1_ready`` 为触发间隔
    是否结束。``c4_stacks`` 按角色记录先导之佑剩余次数，``c4_cooldown`` 为仍在十六秒限制内的角色。
    """
    owner: ClassVar[CharacterIdentity] = NICOLE
    source_id: CharacterId = NICOLE.character_id
    kenosis_active: bool = Field(default=False, strict=True)
    kenosis_attack: float = Field(default=0, ge=0, allow_inf_nan=False)
    theosis: list[CharacterId] = Field(default_factory=list)
    theosis_pending: list[CharacterId] = Field(default_factory=list)
    burst_active: bool = Field(default=False, strict=True)
    burst_level: int = Field(default=10, ge=1, le=15, strict=True)
    projections: int = Field(default=0, ge=0, le=MAX_PROJECTIONS, strict=True)
    projection_ready: bool = Field(default=True, strict=True)
    c1_ready: bool = Field(default=True, strict=True)
    c4_stacks: CharacterMap[int] = Field(default_factory=dict)
    c4_cooldown: list[CharacterId] = Field(default_factory=list)

    @field_validator('c4_stacks')
    @classmethod
    def bounded_c4(cls, value):
        if any(type(v) is not int or not 0 <= v <= C4_STACKS for v in value.values()):
            raise ValueError(f'Guiding Grace stacks must be integers from 0 to {C4_STACKS}')
        return value

    def holds_theosis(self, identity) -> bool:
        return identity in self.theosis or identity in self.theosis_pending
