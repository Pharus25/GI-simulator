"""枫原万叶的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, KAEDEHARAKAZUHA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState

AbsorbElement = Literal['pyro', 'hydro', 'electro', 'cryo']


class KazuhaState(OwnedCharacterState):
    """枫原万叶状态。

    ``midare_ready`` 表示千早振后的乱岚拨止窗口，``midare_hold`` 记录该次战技是否长按（决定下落帧数）。
    ``skill_absorb`` / ``field_absorb`` 为战技与流风秋野吸收的元素；``field_active`` 与 ``field_level``
    描述流风秋野；``c6_active`` 为六命附魔窗口。``field_absorb_first`` 为按帧战斗在每次判定前设置的结算先后：附加
    元素伤害能与敌人身上的元素反应时先于风元素持续伤害结算（见 ``battle.order_field_tick``）。
    """
    owner: ClassVar[CharacterIdentity] = KAEDEHARAKAZUHA
    source_id: CharacterId = KAEDEHARAKAZUHA.character_id
    midare_ready: bool = Field(default=False, strict=True)
    midare_hold: bool = Field(default=False, strict=True)
    skill_absorb: AbsorbElement | None = None
    field_active: bool = Field(default=False, strict=True)
    field_level: int = Field(default=10, ge=1, le=15, strict=True)
    field_absorb: AbsorbElement | None = None
    c6_active: bool = Field(default=False, strict=True)
    field_absorb_first: bool = Field(default=False, strict=True)
