"""薇斯纳的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar, Literal
from pydantic import Field, model_validator
from gi_simulator.catalog.characters import CharacterIdentity, VESNA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import MAX_ESSENCE, PINIONS_PER_ESSENCE, A1_MAX_STACKS, C1_MAX_LEVEL_CASTS, MAX_LEVEL


class VesnaState(OwnedCharacterState):
    """薇斯纳状态。

    ``mode`` 表示巡风列装；``essence_progress`` 为以风翎次数计的剑气（每六次一层，``essence`` 为层数）。
    ``level`` 为下一次翔风剑的境界（1～3），``max_level_casts`` 为本次巡风列装已施放的三阶次数。
    ``discipline`` 为整肃各层的编号（各自计时）；``radiance`` 显式接口由调用方设置，按帧战斗同步。
    ``ending`` 表示已施放最后一次最高境界翔风剑：其伤害仍按巡风列装结算，下一动作或本动作结束时退出。
    ``transpose_ready`` 为六命施放三阶翔风剑后五秒内可施放翔风剑·变移。
    """
    owner: ClassVar[CharacterIdentity] = VESNA
    source_id: CharacterId = VESNA.character_id
    mode: bool = Field(default=False, strict=True)
    essence_progress: int = Field(default=0, ge=0, le=MAX_ESSENCE * PINIONS_PER_ESSENCE, strict=True)
    level: int = Field(default=1, ge=1, le=MAX_LEVEL, strict=True)
    max_level_casts: int = Field(default=0, ge=0, le=C1_MAX_LEVEL_CASTS, strict=True)
    free_max_level: bool = Field(default=False, strict=True)
    discipline: list[int] = Field(default_factory=list, max_length=A1_MAX_STACKS)
    next_layer: int = Field(default=1, ge=1, strict=True)
    radiance: Literal['none', 'stellar_conduct', 'stellar_swirl'] = 'none'
    transpose_ready: bool = Field(default=False, strict=True)
    ending: bool = Field(default=False, strict=True)

    @property
    def essence(self) -> float:
        return self.essence_progress / PINIONS_PER_ESSENCE

    @model_validator(mode='after')
    def layers_unique(self):
        if len(set(self.discipline)) != len(self.discipline) or any(i >= self.next_layer for i in self.discipline):
            raise ValueError('Discipline layers require distinct IDs below next_layer')
        return self
