"""布伦妮的持久状态与显式输入；无时钟，各状态的到期由调用方或按帧适配器推进。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, PRUNE
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState

ConvertElement = Literal['pyro', 'hydro', 'electro', 'cryo']


class PruneState(OwnedCharacterState):
    """布伦妮状态。

    ``recast``：可重新施放咚锵锵·裁魔之惩时记下的被扩散元素（None 表示不在窗口内）；``hunt``：诱巫饵铃处于寻猎模式；
    ``rally``：其他角色处于「振铃鼓舞」；``rally_bonus``：振铃鼓舞的伤害提升（百分点，按触发时布伦妮的攻击力）；
    ``c2_attack``：二命「寻猎魔女」的攻击力提升（百分点，寻猎期间生效）；``c6_window``：六命加成窗口；
    ``c6_holder``：获得六命攻击力加成的场上角色序号。
    """
    owner: ClassVar[CharacterIdentity] = PRUNE
    source_id: CharacterId = PRUNE.character_id
    recast: ConvertElement | None = None
    hunt: bool = Field(default=False, strict=True)
    rally: bool = Field(default=False, strict=True)
    rally_bonus: float = Field(default=0, ge=0, le=50, allow_inf_nan=False)
    c2_attack: float = Field(default=0, ge=0, le=40, allow_inf_nan=False)
    c6_window: bool = Field(default=False, strict=True)
    c6_holder: int | None = Field(default=None, ge=0, strict=True)


class PruneInputs(StrictModel):
    """``element``：施放战技时该次攻击扩散的元素（开启重新施放窗口），或突破一 / 四命狩灾誓锤（hammer / ricochet_*）的元素；
    ``defer``：寻猎模式由按帧适配器在爆发后 57 帧开启（gcsim）。"""
    element: ConvertElement | None = None
    defer: bool = Field(default=False, strict=True)
