"""希诺宁的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field, field_validator
from gi_simulator.catalog.characters import CharacterIdentity, XILONEN
from gi_simulator.catalog.references import CharacterId, CharacterMap
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import C4_STACKS


class XilonenState(OwnedCharacterState):
    """``blessing`` / ``nightsoul``：夜魂加持与夜魂值；``samplers``：全部采样激活（15 秒）；``skill_level``；
    ``a1_ready`` / ``a4_ready``：突破限频；``a4_defense``：突破四防御力提升；``c4``：各角色剩余的荣花之赐次数；
    ``c6`` / ``c6_ready``：永夜的祝福与其 15 秒限频；``blessing_expiring``：时间限制已到，等当前普攻 / 下落攻击结束
    再退出夜魂加持（gcsim SetExtendNsStates）。"""
    owner: ClassVar[CharacterIdentity] = XILONEN
    source_id: CharacterId = XILONEN.character_id
    blessing: bool = Field(default=False, strict=True)
    nightsoul: float = Field(default=0, ge=0, le=90, allow_inf_nan=False)
    samplers: bool = Field(default=False, strict=True)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    a1_ready: bool = Field(default=True, strict=True)
    a4_ready: bool = Field(default=True, strict=True)
    a4_defense: bool = Field(default=False, strict=True)
    c4: CharacterMap[int] = Field(default_factory=dict)
    c6: bool = Field(default=False, strict=True)
    c6_ready: bool = Field(default=True, strict=True)
    blessing_expiring: bool = Field(default=False, strict=True)

    @field_validator('c4')
    @classmethod
    def bounded_c4(cls, value):
        if any(type(v) is not int or not 0 <= v <= C4_STACKS for v in value.values()):
            raise ValueError(f'Gift of Blossoms charges must be integers from 0 to {C4_STACKS}')
        return value
