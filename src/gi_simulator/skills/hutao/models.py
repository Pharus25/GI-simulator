"""胡桃的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, HUTAO
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class HutaoState(OwnedCharacterState):
    """``paramita`` / ``paramita_attack``：彼岸蝶舞与进入时确定的攻击力提升；``skill_level``；
    ``blossom`` / ``blossom_ticking``：敌人身上的血梅香与其伤害计时是否在进行。"""
    owner: ClassVar[CharacterIdentity] = HUTAO
    source_id: CharacterId = HUTAO.character_id
    paramita: bool = Field(default=False, strict=True)
    paramita_attack: float = Field(default=0, ge=0, allow_inf_nan=False)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    blossom: bool = Field(default=False, strict=True)
    blossom_ticking: bool = Field(default=False, strict=True)
