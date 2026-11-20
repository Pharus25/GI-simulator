"""法尔伽的持久状态；无时钟，四风将起的恢复由调用方或按帧适配器推进。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, VARKA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import FOUR_WINDS_CHARGES, FOUR_WINDS_COOLDOWN, MAX_REDUCTIONS, A4_MAX_STACKS


class VarkaState(OwnedCharacterState):
    """法尔伽状态。

    ``mode`` 为狂飙突进；``charges`` 为四风将起可用次数，``recovery`` 为正在恢复的一次所余秒数
    （其后排队的每次另需 11 秒）；``reductions`` 为本次狂飙突进已缩短冷却的次数。
    ``brew`` 为一命歌中的佳酿，``brew_hits`` 为本次施放中仍按 200% 结算的命中数。
    ``conversion`` 为队伍转化元素（初始化时按队伍确定）。
    ``oath`` 为苍牙之誓层数，``oath_cooldowns`` 为 1 秒内已提供过一层的角色。
    """
    owner: ClassVar[CharacterIdentity] = VARKA
    source_id: CharacterId = VARKA.character_id
    mode: bool = Field(default=False, strict=True)
    conversion: Literal['none', 'pyro', 'hydro', 'electro', 'cryo'] = 'none'
    charges: int = Field(default=FOUR_WINDS_CHARGES, ge=0, le=FOUR_WINDS_CHARGES, strict=True)
    recovery: float = Field(default=0, ge=0, le=FOUR_WINDS_COOLDOWN, allow_inf_nan=False)
    reductions: int = Field(default=0, ge=0, le=MAX_REDUCTIONS, strict=True)
    brew: bool = Field(default=False, strict=True)
    brew_hits: int = Field(default=0, ge=0, strict=True)
    oath: int = Field(default=0, ge=0, le=A4_MAX_STACKS, strict=True)
    oath_cooldowns: list[CharacterId] = Field(default_factory=list)
    free_azure_devour: bool = Field(default=False, strict=True)
    free_four_winds: bool = Field(default=False, strict=True)
