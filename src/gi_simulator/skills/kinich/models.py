"""基尼奇的持久状态；无时钟，到期由调用方（``mechanics.expire_kinich``）或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, KINICH
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import NIGHTSOUL_MAX, A4_MAX_STACKS


class KinichState(OwnedCharacterState):
    """``blessing`` / ``nightsoul``：夜魂加持与夜魂值。``desolation``：敌人处于噩地。``a1_ready``：突破一 0.8 秒限频。
    ``hunter``：猎人心得层数。``cannon_flat``：最近一次迴猎贯鳞炮消耗猎人心得得到的附加伤害（命中及六命弹跳使用）。
    ``c2_available``：本次夜魂加持的首次迴猎贯鳞炮尚未施放；``c2_boost``：最近一次炮击获得二命增伤。
    ``c4_ready``：四命回能 2.8 秒限频。"""
    owner: ClassVar[CharacterIdentity] = KINICH
    source_id: CharacterId = KINICH.character_id
    blessing: bool = Field(default=False, strict=True)
    nightsoul: float = Field(default=0, ge=0, le=NIGHTSOUL_MAX, allow_inf_nan=False)
    desolation: bool = Field(default=False, strict=True)
    a1_ready: bool = Field(default=True, strict=True)
    hunter: int = Field(default=0, ge=0, le=A4_MAX_STACKS, strict=True)
    cannon_flat: float = Field(default=0, ge=0, allow_inf_nan=False)
    c2_available: bool = Field(default=False, strict=True)
    c2_boost: bool = Field(default=False, strict=True)
    c4_ready: bool = Field(default=True, strict=True)
