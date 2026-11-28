"""伊涅芙的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, INEFFA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class IneffaState(OwnedCharacterState):
    """伊涅芙状态。

    ``birgitta_slot``：最近一次召唤所用的周期槽位（a / b 交替；新的薇尔琪塔在其召唤帧才替换旧的，gcsim 同）。
    ``birgitta_active`` / ``skill_level``：薇尔琪塔在场，以及最近一次元素战技的最终等级（放电按该等级计算；
    由爆发召唤时沿用，默认 10）。``thundercloud`` 表示薇尔琪塔附近存在月感电雷暴云（突破一）：显式接口由
    调用方写入，按帧战斗在每次放电前从元素系统同步。
    ``shield_active`` / ``shield_absorption`` 记录护盾存在与基础吸收量；按帧战斗中护盾被击破时随之结束。
    ``a4_mastery``：参数重构提供的元素精通（施放爆发时按伊涅芙攻击力计算），0 表示未生效。
    ``c1_active``：载流复合生效中。``c4_ready`` / ``c6_ready``：四命、六命的限频。
    """
    owner: ClassVar[CharacterIdentity] = INEFFA
    source_id: CharacterId = INEFFA.character_id
    birgitta_active: bool = Field(default=False, strict=True)
    birgitta_slot: Literal['a', 'b'] = 'b'
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    thundercloud: bool = Field(default=False, strict=True)
    shield_active: bool = Field(default=False, strict=True)
    shield_absorption: float = Field(default=0, ge=0, allow_inf_nan=False)
    a4_mastery: float = Field(default=0, ge=0, allow_inf_nan=False)
    c1_active: bool = Field(default=False, strict=True)
    c4_ready: bool = Field(default=True, strict=True)
    c6_ready: bool = Field(default=True, strict=True)
