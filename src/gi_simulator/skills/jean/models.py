"""琴的持久状态与逐段输入；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, JEAN
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from gi_simulator.models.base import StrictModel
from .definition import FIELD_TICKS, C6_HITS


class JeanState(OwnedCharacterState):
    """琴状态。

    ``field_active`` 与 ``field_level`` 描述蒲公英领域，``field_ticks`` 为已结算的领域判定次数（第 0 次为展开时的
    全队治疗，之后为持续治疗，第 ``FIELD_TICKS`` 次同时结算离开领域的伤害）；``skill_c1`` 表示本次风压剑满足一命
    （长按至少 1 秒）；``c6_hits`` 为领域消失后六命减伤剩余的受击次数。
    """
    owner: ClassVar[CharacterIdentity] = JEAN
    source_id: CharacterId = JEAN.character_id
    field_active: bool = Field(default=False, strict=True)
    field_level: int = Field(default=10, ge=1, le=15, strict=True)
    field_ticks: int = Field(default=0, ge=0, le=FIELD_TICKS + 1, strict=True)
    skill_c1: bool = Field(default=False, strict=True)
    c6_hits: int = Field(default=0, ge=0, le=C6_HITS, strict=True)


class JeanHitInputs(StrictModel):
    """``a1_heal``：本段普通攻击命中是否触发突破一的治疗（50% 几率）。显式接口由调用方确认，未提供时不触发；
    按帧战斗逐段抽样填写。"""
    a1_heal: bool | None = None
