"""克洛琳德的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, CLORINDE
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class ClorindeState(OwnedCharacterState):
    """``vigil``：夜巡；``swift_index``：下一发驰猎在三段连射中的位置（帧数据用，其他动作后重置）；``a1_slots`` / ``a4_slots``：破夜的明焰 / 契令的酬偿各层的槽位，按获得先后排列（满层时刷新最早的一层）；
    ``surging_ready``：流涌之刃间隔已过；``c1_ready``：一命夜巡之影间隔已过；``c6`` / ``c6_shades`` / ``c6_shade_ready``：
    六命暴击窗口、本次夜巡剩余的明烛之影次数与 1 秒间隔；``pending_bond``：夜巡中被转化的治疗量（治疗结算后赋予）。"""
    owner: ClassVar[CharacterIdentity] = CLORINDE
    source_id: CharacterId = CLORINDE.character_id
    vigil: bool = Field(default=False, strict=True)
    swift_index: int = Field(default=0, ge=0, le=2, strict=True)
    a1_slots: list[int] = Field(default_factory=list, max_length=3)
    a4_slots: list[int] = Field(default_factory=list, max_length=2)
    surging_ready: bool = Field(default=True, strict=True)
    c1_ready: bool = Field(default=True, strict=True)
    c6: bool = Field(default=False, strict=True)
    c6_shades: int = Field(default=0, ge=0, le=6, strict=True)
    c6_shade_ready: bool = Field(default=True, strict=True)
    pending_bond: float = Field(default=0, ge=0, allow_inf_nan=False)
