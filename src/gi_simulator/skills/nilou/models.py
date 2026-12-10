"""妮露的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, NILOU
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class NilouState(OwnedCharacterState):
    """妮露状态。

    ``pirouette`` / ``step``：翩转与已完成的舞步数（0~2）；``skill_level``：施放战技时的最终等级。
    ``prayer``：祷月；``aura``：净天水环；``chalice``：金杯的丰馈（全队）；``bloom_mastery``：草原核或丰穰之核爆炸命中角色后的精通 +100。
    ``c4_active``：四命爆发增伤窗口。
    """
    owner: ClassVar[CharacterIdentity] = NILOU
    source_id: CharacterId = NILOU.character_id
    pirouette: bool = Field(default=False, strict=True)
    step: int = Field(default=0, ge=0, le=2, strict=True)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    prayer: bool = Field(default=False, strict=True)
    aura: bool = Field(default=False, strict=True)
    chalice: bool = Field(default=False, strict=True)
    bloom_mastery: bool = Field(default=False, strict=True)
    c4_active: bool = Field(default=False, strict=True)
    c4_pending: bool = Field(default=False, strict=True)
