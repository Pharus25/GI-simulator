"""娜维娅的持久状态；无时钟，到期由调用方（``mechanics.expire_navia``）或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, NAVIA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import SHRAPNEL_MAX


class NaviaState(OwnedCharacterState):
    """``shrapnel``：裂晶弹片。``fired``：最近一次射击消耗的弹片数（晶弹命中时据此增伤）。``blade_shrapnel``：待命中的
    流涌之刃沿用的弹片数（None 表示沿用 ``fired``）。``a1``：突破一窗口。``burst_gain_ready`` / ``lunar_gain_ready``：
    炮击（2.4 秒）与月结晶（1 秒）积攒弹片的限频已就绪。``c2_ready``：本次射击的二命支援炮击尚未降下。"""
    owner: ClassVar[CharacterIdentity] = NAVIA
    source_id: CharacterId = NAVIA.character_id
    shrapnel: int = Field(default=0, ge=0, le=SHRAPNEL_MAX, strict=True)
    fired: int = Field(default=0, ge=0, le=SHRAPNEL_MAX, strict=True)
    blade_shrapnel: int | None = Field(default=None, ge=0, le=SHRAPNEL_MAX, strict=True)
    a1: bool = Field(default=False, strict=True)
    burst_gain_ready: bool = Field(default=True, strict=True)
    lunar_gain_ready: bool = Field(default=True, strict=True)
    c2_ready: bool = Field(default=False, strict=True)
