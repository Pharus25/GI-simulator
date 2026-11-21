"""菲林斯的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, FLINS
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class FlinsState(OwnedCharacterState):
    """菲林斯状态。

    ``flame``：幽焰显迹模式；``skill_level`` 为进入模式时元素战技的最终等级（模式普攻、重击与北国枪阵按它计算）。
    ``symphony_ready``：北国枪阵后六秒内，元素爆发替换为雷霆交响。``c2_pending``：二命下一次普攻命中追加伤害。
    ``thundercloud``：附近存在月感电雷暴云；显式接口由调用方写入，按帧战斗在每次动作前从元素系统同步。
    ``c1_ready``：一命回能限频。
    """
    owner: ClassVar[CharacterIdentity] = FLINS
    source_id: CharacterId = FLINS.character_id
    flame: bool = Field(default=False, strict=True)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    symphony_ready: bool = Field(default=False, strict=True)
    c2_pending: bool = Field(default=False, strict=True)
    thundercloud: bool = Field(default=False, strict=True)
    c1_ready: bool = Field(default=True, strict=True)
