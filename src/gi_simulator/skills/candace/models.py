"""坎蒂丝的持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, CANDACE
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class CandaceState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = CANDACE
    source_id: CharacterId = CANDACE.character_id
    # 赤冕祝祷是否存在；显式接口施放爆发时开启，由调用方用 expire_candace 结束。
    crown_active: bool = False
    crown_level: int = Field(default=10, strict=True, ge=1, le=15)
    # 仍有赤冕祝祷水元素附魔的队员 ID（按帧战斗维护；显式接口直接看当前场上角色）。
    infused_members: list[int] = Field(default_factory=list)
    battle_managed: bool = False


class CandaceInputs(StrictModel):
    """按帧战斗由适配器填写：本段出手时的生命值上限（gcsim 在出手时算好固定伤害）。"""
    cast_hp: float | None = Field(default=None, gt=0, allow_inf_nan=False)
