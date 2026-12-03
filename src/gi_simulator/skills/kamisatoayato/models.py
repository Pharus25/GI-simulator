"""神里绫人的持久状态与逐段输入；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, KAMISATOAYATO
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class KamisatoayatoState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = KAMISATOAYATO
    source_id: CharacterId = KAMISATOAYATO.character_id
    # 「泷廻鉴花」状态、当前战技最终等级、浪闪层数（0～4，二命 0～5）与 0.1 秒叠层间隔就绪标记。
    skill_active: bool = False
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    namisen_stacks: int = Field(default=0, ge=0, le=5, strict=True)
    namisen_icd_ready: bool = True
    # 「神里流·水囿」领域存在、爆发最终等级与已触发的水花剑跳数。
    burst_active: bool = False
    burst_level: int = Field(default=10, ge=1, le=15, strict=True)
    burst_ticks: int = Field(default=0, ge=0, strict=True)
    # 一命敌人生命值 ≤ 50%：无敌人血量模型，由调用方显式声明（默认 False，同 gcsim 非按血量模式）。
    c1_enemy_below_half: bool = False
    # 四命全队普通攻击攻速 +15%（持续 15 秒）。
    c4_active: bool = False
    # 六命：施放战技后下一次瞬水剑命中触发 2 次额外瞬水剑。
    c6_ready: bool = False


class KamisatoayatoHitInputs(StrictModel):
    # 按帧战斗在瞬水剑快照帧（第 0 帧）捕获的浪闪层数；显式接口省略时按当前状态读取。
    namisen_stacks: int | None = Field(default=None, ge=0, le=5, strict=True)
