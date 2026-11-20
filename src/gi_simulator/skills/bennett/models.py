"""班尼特的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, BENNETT
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class BennettState(OwnedCharacterState):
    """班尼特状态。

    ``field_active``：鼓舞领域存在；``field_level`` 为施放时的爆发最终等级；
    ``field_attack`` 为施放时按班尼特基础攻击力算出的攻击力加成数值；
    ``field_first_tick`` 表示下一次领域判定是首次判定（不治疗）。
    """
    owner: ClassVar[CharacterIdentity] = BENNETT
    source_id: CharacterId = BENNETT.character_id
    field_active: bool = Field(default=False, strict=True)
    field_level: int = Field(default=10, ge=1, le=15, strict=True)
    field_attack: float = Field(default=0, ge=0, allow_inf_nan=False)
    field_first_tick: bool = Field(default=True, strict=True)
