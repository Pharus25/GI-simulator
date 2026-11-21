"""哥伦比娅的持久状态；无时钟，到期与引力值积攒由调用方或按帧适配器推进。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, COLUMBINA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import A1_MAX_STACKS

LunarType = Literal['lc', 'lb', 'lcr']


class ColumbinaState(OwnedCharacterState):
    """哥伦比娅状态。

    ``ripple`` / ``skill_level``：引力涟漪存在，以及施放战技时的最终等级（持续伤害与引力干涉按它计算）。
    ``gravity_lc`` / ``gravity_lb`` / ``gravity_lcr``：各类月曜反应积攒的引力值；``gravity_last`` 为最近一次月曜反应类型，
    ``gravity_signal`` 表示自上次积攒检查以来队伍又触发了月曜反应或造成了月曜反应伤害（按帧适配器据此续期两秒窗口）。
    ``domain`` / ``burst_level``：月之领域与施放时的爆发最终等级。``a1_stacks``：月诱层数。
    ``c2_type``：皎辉生效时本次引力干涉的类型（None 表示未生效）；``c2_hp``：皎辉时哥伦比娅的生命值上限（满辉加成按它计算）。
    ``c6_types``：六命暴伤提升生效的月曜反应类型。``moondew_pending``：本次重击转为月露涤荡（按帧适配器写入）。
    ``c1_pending``：一命本次战技立即触发的引力干涉尚待执行（按帧适配器随后启动对应动作）。
    ``c4_flat`` / ``c4_apply``：四命本次引力干涉每段的加算伤害，以及下一次月曜伤害是否属于这次引力干涉。
    """
    owner: ClassVar[CharacterIdentity] = COLUMBINA
    source_id: CharacterId = COLUMBINA.character_id
    ripple: bool = Field(default=False, strict=True)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    gravity_lc: float = Field(default=0, ge=0, allow_inf_nan=False)
    gravity_lb: float = Field(default=0, ge=0, allow_inf_nan=False)
    gravity_lcr: float = Field(default=0, ge=0, allow_inf_nan=False)
    gravity_last: LunarType | None = None
    gravity_signal: bool = Field(default=False, strict=True)
    domain: bool = Field(default=False, strict=True)
    burst_level: int = Field(default=10, ge=1, le=15, strict=True)
    a1_stacks: int = Field(default=0, ge=0, le=A1_MAX_STACKS, strict=True)
    c2_type: LunarType | None = None
    c2_hp: float = Field(default=0, ge=0, allow_inf_nan=False)
    c6_types: set[LunarType] = Field(default_factory=set)
    moondew_pending: bool = Field(default=False, strict=True)
    c1_pending: bool = Field(default=False, strict=True)
    c4_flat: float = Field(default=0, ge=0, allow_inf_nan=False)
    c4_apply: bool = Field(default=False, strict=True)
    c1_ready: bool = Field(default=True, strict=True)
    c4_ready: bool = Field(default=True, strict=True)

    @property
    def gravity(self) -> float:
        return self.gravity_lc + self.gravity_lb + self.gravity_lcr
