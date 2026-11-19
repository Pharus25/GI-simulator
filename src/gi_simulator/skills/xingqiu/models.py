"""行秋的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, XINGQIU
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import RAIN_SWORDS, C1_EXTRA_SWORDS


class XingqiuState(OwnedCharacterState):
    """行秋状态。

    ``rain_swords`` 为当前雨帘剑数量，``skill_level`` 为最近一次元素战技的最终等级（决定减伤比例）。
    ``stance_active`` 表示虹剑势，``burst_level`` 为其最终等级，``wave_index`` 为已召唤的剑雨波数。
    ``pending_heals`` 为待结算的突破一治疗次数；``c6_energy_pending`` 表示本波剑雨命中时回能。
    """
    owner: ClassVar[CharacterIdentity] = XINGQIU
    source_id: CharacterId = XINGQIU.character_id
    rain_swords: int = Field(default=0, ge=0, le=RAIN_SWORDS + C1_EXTRA_SWORDS, strict=True)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    stance_active: bool = Field(default=False, strict=True)
    burst_level: int = Field(default=10, ge=1, le=15, strict=True)
    wave_index: int = Field(default=0, ge=0, strict=True)
    pending_heals: int = Field(default=0, ge=0, strict=True)
    c6_energy_pending: bool = Field(default=False, strict=True)
