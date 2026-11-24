"""阿蕾奇诺的持久状态；生命之契记在 ``health_states[...].bond``，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, ARLECCHINO
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from gi_simulator.models.base import StrictModel


class ArlecchinoState(OwnedCharacterState):
    """阿蕾奇诺状态（单目标）。

    ``directive``：敌人带有血偿勒令；``directive_level``：1 为普通勒令，2 为血偿勒令·结；``limit``：施放战技后
    35 秒的生命之契上限窗口，``limit_bond`` / ``limit_max`` 为窗口内已经由勒令赋予的数值与上限；
    ``c6``：六命暴击加成生效中，``c6_ready``：可以再次触发六命暴击加成。
    """
    owner: ClassVar[CharacterIdentity] = ARLECCHINO
    source_id: CharacterId = ARLECCHINO.character_id
    directive: bool = Field(default=False, strict=True)
    directive_level: int = Field(default=0, strict=True, ge=0, le=2)
    limit: bool = Field(default=False, strict=True)
    limit_bond: float = Field(default=0, ge=0, allow_inf_nan=False)
    limit_max: float = Field(default=0, ge=0, allow_inf_nan=False)
    c6: bool = Field(default=False, strict=True)
    c6_ready: bool = Field(default=True, strict=True)


class ArlecchinoHitInputs(StrictModel):
    """``consume_ready``：本段命中是否通过红死之宴消耗生命之契的 0.03 秒间隔；``None`` 表示未提供（显式接口，
    视为通过），按帧战斗逐段填写。"""
    consume_ready: bool | None = None
