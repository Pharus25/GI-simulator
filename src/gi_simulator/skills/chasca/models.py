"""恰斯卡的持久状态与显式输入；无时钟、不抽随机数，到期与抽样由调用方或按帧适配器推进。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, CHASCA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import MAGAZINE, SKILL_NIGHTSOUL

ShellElement = Literal['anemo', 'pyro', 'hydro', 'cryo', 'electro']
ConvertedElement = Literal['pyro', 'hydro', 'cryo', 'electro']


class ChascaState(OwnedCharacterState):
    """``blessing`` / ``nightsoul``：夜魂加持与夜魂值。``skill_level``：进入加持时的战技最终等级。
    ``magazine``：下一次多重瞄准按装填顺序（第一～六枚）的子弹元素；为空时按队伍确定性装填（见
    ``mechanics.load_magazine``），按帧战斗每次长按后重新随机装填（gcsim 同）。``c2_ready`` / ``c4_ready``：本次多重瞄准 /
    本次爆发尚未触发二命 / 四命的追加伤害。"""
    owner: ClassVar[CharacterIdentity] = CHASCA
    source_id: CharacterId = CHASCA.character_id
    blessing: bool = Field(default=False, strict=True)
    nightsoul: float = Field(default=0, ge=0, le=SKILL_NIGHTSOUL, allow_inf_nan=False)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    magazine: list[ShellElement] = Field(default_factory=list, max_length=MAGAZINE)
    c2_ready: bool = Field(default=True, strict=True)
    c4_ready: bool = Field(default=True, strict=True)


class ChascaInputs(StrictModel):
    """本次动作的显式输入。

    ``magazine``：本次多重瞄准的子弹元素（按装填顺序，覆盖状态中的弹匣）。``loaded``：实际装填并发射的子弹数（按帧战斗中
    夜魂加持在蓄力时结束会少于动作键的数量）；对多重瞄准点按为 0 表示加持已结束、点按未造成伤害。``c6_instant``：本次
    多重瞄准处于六命「命袭」状态（立即完成蓄力、暴击伤害提升）。``burst_elements``：本次爆发溢光索魂弹的元素（依次对应
    前几枚索魂弹）。``burning_element``：突破四流焰追影弹的转化元素，``None`` 为风元素。"""
    magazine: list[ShellElement] | None = Field(default=None, min_length=MAGAZINE, max_length=MAGAZINE)
    loaded: int | None = Field(default=None, ge=0, le=MAGAZINE, strict=True)
    c6_instant: bool = Field(default=False, strict=True)
    burst_elements: list[ConvertedElement] | None = Field(default=None, max_length=MAGAZINE)
    burning_element: ConvertedElement | None = None
