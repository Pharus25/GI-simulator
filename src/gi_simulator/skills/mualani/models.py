"""玛拉妮的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, MUALANI
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class MualaniState(OwnedCharacterState):
    """``blessing`` / ``nightsoul``：夜魂加持与夜魂值；``momentum``：浪势充能；``puffers``：本次加持已产生的豚豚球；
    ``puffer_pending``：已产生、尚未拾取的豚豚球；``c1_ready``：本次加持一命增伤尚未使用；``a4_stacks``：逐浪心得；
    ``burst_stacks``：最近一次爆瀑飞弹施放时清除的层数；``bite_momentum``：最近一次鲨鲨撕咬出手时锁定的浪势充能
    层数（命中时按它结算倍率，gcsim 同）；``after_dash``：上一动作是冲浪冲刺（跳跃消耗改为 14 点）；
    ``skill_level``：进入加持时的战技最终等级。"""
    owner: ClassVar[CharacterIdentity] = MUALANI
    source_id: CharacterId = MUALANI.character_id
    blessing: bool = Field(default=False, strict=True)
    nightsoul: float = Field(default=0, ge=0, le=60, allow_inf_nan=False)
    momentum: int = Field(default=0, strict=True, ge=0, le=3)
    puffers: int = Field(default=0, strict=True, ge=0, le=2)
    puffer_pending: int = Field(default=0, strict=True, ge=0, le=2)
    c1_ready: bool = Field(default=True, strict=True)
    a4_stacks: int = Field(default=0, strict=True, ge=0, le=3)
    burst_stacks: int = Field(default=0, strict=True, ge=0, le=3)
    bite_momentum: int = Field(default=0, strict=True, ge=0, le=3)
    after_dash: bool = Field(default=False, strict=True)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
