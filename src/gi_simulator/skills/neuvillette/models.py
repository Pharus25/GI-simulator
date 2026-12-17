"""那维莱特的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, NEUVILLETTE
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class NeuvilletteState(OwnedCharacterState):
    """``droplets``：场上的源水之滴数；``glory``：仍有效的遗龙之荣（按反应种类）；``thorn_ready``：灵息之刺限频；
    ``c4_ready``：四命限频。"""
    owner: ClassVar[CharacterIdentity] = NEUVILLETTE
    source_id: CharacterId = NEUVILLETTE.character_id
    droplets: int = Field(default=0, ge=0, le=20, strict=True)
    glory: list[str] = Field(default_factory=list, max_length=9)
    thorn_ready: bool = Field(default=True, strict=True)
    c4_ready: bool = Field(default=True, strict=True)


class NeuvilletteInputs(StrictModel):
    """衡平推裁吸收的源水之滴数。按帧战斗在吸收帧（施放后第 3 帧，含前摇）结算并另行扣减，显式接口不提供时取场上数量。

    ``deferred_final``：六命按帧战斗中最后一次结算（及延长后的各次）由战斗另行发起，本动作只结算之前的各次。"""
    picked: int = Field(ge=0, le=3, strict=True)
    deferred_final: bool = Field(default=False, strict=True)
