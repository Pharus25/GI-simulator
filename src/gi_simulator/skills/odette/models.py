"""奥黛塔的持久状态；无时钟，到期、华彩转移与辉映由调用方或按帧适配器提供。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, ODETTE
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import A1_STACKS, C1_EXTRA_STACKS

MAX_SPLENDOR = A1_STACKS + C1_EXTRA_STACKS
Radiance = Literal['none', 'stellar_conduct', 'stellar_swirl']


class OdetteState(OwnedCharacterState):
    """奥黛塔状态。

    ``radiance`` 为奥黛塔当前辉映状态：显式接口由调用方设置，按帧战斗从元素系统同步。
    ``splendor_self`` / ``splendor_others`` 为奥黛塔与其他队员（共享）的华彩层数，倒影退场时清除。
    ``next_move`` 为倒影下一次舞步；``upgraded`` 表示破晓终奏后的舞步星烁强化。
    """
    owner: ClassVar[CharacterIdentity] = ODETTE
    source_id: CharacterId = ODETTE.character_id
    radiance: Radiance = 'none'
    double_active: bool = Field(default=False, strict=True)
    next_move: Literal['plume', 'wing'] = 'plume'
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    recast_ready: bool = Field(default=False, strict=True)
    upgraded: bool = Field(default=False, strict=True)
    dream_active: bool = Field(default=False, strict=True)
    dream_bonus: float = Field(default=0, ge=0, allow_inf_nan=False)
    splendor_self: int = Field(default=0, ge=0, le=MAX_SPLENDOR, strict=True)
    splendor_others: int = Field(default=0, ge=0, le=MAX_SPLENDOR, strict=True)
    c4_ready: bool = Field(default=True, strict=True)
