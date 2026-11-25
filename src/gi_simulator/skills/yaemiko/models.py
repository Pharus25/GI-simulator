"""八重神子的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, YAEMIKO
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class YaeMikoState(OwnedCharacterState):
    """``sakura``：存在的杀生樱槽位，按创造先后排列（每株对应持续效果 ``yaemiko.sakura_<槽位>``）；
    ``skill_level``：最近一次创造杀生樱时的战技最终等级（落雷按它结算）；``thunderbolts``：最近一次爆发摧毁的杀生樱数。"""
    owner: ClassVar[CharacterIdentity] = YAEMIKO
    source_id: CharacterId = YAEMIKO.character_id
    sakura: list[int] = Field(default_factory=list, max_length=3)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    thunderbolts: int = Field(default=0, ge=0, le=3, strict=True)
