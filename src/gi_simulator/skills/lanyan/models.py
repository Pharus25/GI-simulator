"""蓝砚的持久状态与显式输入；无时钟，腾跃到期由调用方或按帧适配器推进。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, LANYAN
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState

AbsorbElement = Literal['pyro', 'hydro', 'electro', 'cryo']


class LanyanState(OwnedCharacterState):
    """蓝砚状态。

    ``leap_back``：因凤缕随翦舞腾跃至空中，下一次普攻或战技抛出翦月环；``absorbed``：这次战技突破一转化的元素
    （None 为未转化）。``skill_level`` 为施放战技时的最终等级（决定护盾吸收量与二命恢复量）；
    ``ring_mastery`` / ``burst_mastery`` 为抛出翦月环 / 施放爆发时的元素精通（突破四的伤害值提升）。
    """
    owner: ClassVar[CharacterIdentity] = LANYAN
    source_id: CharacterId = LANYAN.character_id
    leap_back: bool = Field(default=False, strict=True)
    absorbed: AbsorbElement | None = None
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    ring_mastery: float = Field(default=0, ge=0, allow_inf_nan=False)
    burst_mastery: float = Field(default=0, ge=0, allow_inf_nan=False)


class LanyanInputs(StrictModel):
    """显式接口：``absorb`` 为突进接触时周围的元素（需要突破一才会转化；None 为风元素）。
    ``defer_contact``：施放战技时只重置状态，接触、转化与护盾由按帧适配器在第 7 帧起安排（gcsim）。"""
    absorb: AbsorbElement | None = None
    defer_contact: bool = Field(default=False, strict=True)
