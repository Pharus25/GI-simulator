"""久岐忍的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, KUKISHINOBU
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class KukishinobuState(OwnedCharacterState):
    """``ring`` / ``skill_level``：越祓草轮与施放时的战技等级；``c4_ready``；``c6_active`` / ``c6_ready``。"""
    owner: ClassVar[CharacterIdentity] = KUKISHINOBU
    source_id: CharacterId = KUKISHINOBU.character_id
    ring: bool = Field(default=False, strict=True)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    c4_ready: bool = Field(default=True, strict=True)
    c6_active: bool = Field(default=False, strict=True)
    c6_ready: bool = Field(default=True, strict=True)
