"""希诺宁的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, XILONEN
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class XilonenState(OwnedCharacterState):
    """``blessing`` / ``nightsoul``：夜魂加持与夜魂值；``samplers``：全部采样激活（15 秒）；``skill_level``；
    ``a1_ready`` / ``a4_ready``：突破限频；``a4_defense``：突破四防御力提升。"""
    owner: ClassVar[CharacterIdentity] = XILONEN
    source_id: CharacterId = XILONEN.character_id
    blessing: bool = Field(default=False, strict=True)
    nightsoul: float = Field(default=0, ge=0, le=90, allow_inf_nan=False)
    samplers: bool = Field(default=False, strict=True)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    a1_ready: bool = Field(default=True, strict=True)
    a4_ready: bool = Field(default=True, strict=True)
    a4_defense: bool = Field(default=False, strict=True)
