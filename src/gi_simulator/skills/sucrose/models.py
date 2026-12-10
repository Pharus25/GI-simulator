"""砂糖的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, SUCROSE
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import C4_HITS

AbsorbElement = Literal['pyro', 'hydro', 'electro', 'cryo']


class SucroseState(OwnedCharacterState):
    """砂糖状态。

    ``field_active`` 与 ``field_level`` 描述大型风灵，``field_absorb`` 为其吸收的元素；
    ``c4_hits`` 为四命累计的普攻、重击命中次数（按帧战斗计数）。
    """
    owner: ClassVar[CharacterIdentity] = SUCROSE
    source_id: CharacterId = SUCROSE.character_id
    field_active: bool = Field(default=False, strict=True)
    field_level: int = Field(default=10, ge=1, le=15, strict=True)
    field_absorb: AbsorbElement | None = None
    c4_hits: int = Field(default=0, ge=0, lt=C4_HITS, strict=True)
