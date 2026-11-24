"""夏沃蕾的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, CHEVREUSE
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class ChevreuseState(OwnedCharacterState):
    """``ball``：持有超量装药弹头；``heal_level``：最近一次战技的最终等级（治疗读取）；``c1_ready``：一命限频；
    ``c4_shots``：四命剩余的免冷却长按次数；``c6_slots``：各队员下一层六命增伤使用的独立计时槽（0～2）。"""
    owner: ClassVar[CharacterIdentity] = CHEVREUSE
    source_id: CharacterId = CHEVREUSE.character_id
    ball: bool = Field(default=False, strict=True)
    heal_level: int = Field(default=10, ge=1, le=15, strict=True)
    c1_ready: bool = Field(default=True, strict=True)
    c4_shots: int = Field(default=0, ge=0, le=2, strict=True)
    c6_slots: list[int] = Field(default_factory=lambda: [0, 0, 0, 0], min_length=4, max_length=4)
