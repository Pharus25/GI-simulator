"""塔利雅的持久状态与显式输入；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, DAHLIA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import BENISON_HITS, BENISON_LIMIT


class DahliaState(OwnedCharacterState):
    """塔利雅状态。

    ``favor``：全队处于西风之眷；``burst_level`` 为施放时的爆发最终等级（决定重新唤出的护盾吸收量）。
    ``benison`` 为当前祝颂层数，``benison_generated`` 为本次西风之眷已获得的层数（上限 4），
    ``normal_hits`` 为尚未凑满四次的普通攻击命中数。``shield_active``：圣眷护盾存在；
    ``c2_active``：二命护盾强效持续期间。
    """
    owner: ClassVar[CharacterIdentity] = DAHLIA
    source_id: CharacterId = DAHLIA.character_id
    favor: bool = Field(default=False, strict=True)
    burst_level: int = Field(default=10, ge=1, le=15, strict=True)
    benison: int = Field(default=0, ge=0, le=BENISON_LIMIT, strict=True)
    benison_generated: int = Field(default=0, ge=0, le=BENISON_LIMIT, strict=True)
    normal_hits: int = Field(default=0, ge=0, lt=BENISON_HITS, strict=True)
    shield_active: bool = Field(default=False, strict=True)
    c2_active: bool = Field(default=False, strict=True)


class DahliaInputs(StrictModel):
    """``defer_favor``：施放爆发时只结算伤害并重置祝颂，西风之眷与护盾由单独的 ``favor`` 动作给予
    （按帧战斗在施放 31 帧后自动执行，gcsim）；显式接口默认在施放时一并给予。"""
    defer_favor: bool = Field(default=False, strict=True)
