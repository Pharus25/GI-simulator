"""刻晴的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, KEQING
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class KeqingState(OwnedCharacterState):
    """刻晴状态。

    - ``stiletto``：场上是否存在雷楔标记（决定再次施放战技进入斩击，或重击触发雷暴连斩）。
    - ``infusion``：突破一「抵天雷罚」的雷元素附魔是否生效。
    - ``a4``：突破四「玉衡之贵」的暴击率与充能提升是否生效。
    - ``c4``：四命「调律」的攻击力提升是否生效。
    - ``c6_normal`` / ``c6_charged`` / ``c6_skill`` / ``c6_burst``：六命「廉贞」四项独立计时的雷元素伤害加成。
    """
    owner: ClassVar[CharacterIdentity] = KEQING
    source_id: CharacterId = KEQING.character_id
    stiletto: bool = Field(default=False, strict=True)
    infusion: bool = Field(default=False, strict=True)
    a4: bool = Field(default=False, strict=True)
    c4: bool = Field(default=False, strict=True)
    c6_normal: bool = Field(default=False, strict=True)
    c6_charged: bool = Field(default=False, strict=True)
    c6_skill: bool = Field(default=False, strict=True)
    c6_burst: bool = Field(default=False, strict=True)
