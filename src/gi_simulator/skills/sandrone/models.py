"""桑多涅的持久状态；无时钟，解算功率的自然降低由调用方或按帧适配器推进。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, SANDRONE
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import MAX_POWER, A1_MAX_STACKS, C2_CRIT_DAMAGE


class SandroneState(OwnedCharacterState):
    """桑多涅状态。

    ``power`` 为法洁欧的解算功率，``overdrive`` 为功率过载模式，``decoding`` 为解算（重击）进行中。
    ``radiance`` 为桑多涅当前辉映：显式接口由调用方设置，按帧战斗从元素系统同步。
    ``tactics`` 为改进战术层数，``tactics_progress`` 为未满 10 点的已降低功率。
    """
    owner: ClassVar[CharacterIdentity] = SANDRONE
    source_id: CharacterId = SANDRONE.character_id
    power: float = Field(default=0, ge=0, le=MAX_POWER, allow_inf_nan=False)
    overdrive: bool = Field(default=False, strict=True)
    decoding: bool = Field(default=False, strict=True)
    radiance: Literal['none', 'stellar_conduct', 'stellar_swirl'] = 'none'
    tactics: int = Field(default=0, ge=0, le=A1_MAX_STACKS, strict=True)
    tactics_progress: float = Field(default=0, ge=0, allow_inf_nan=False)
    prism_boost: bool = Field(default=False, strict=True)
    planned_gain: float = Field(default=0, ge=0, allow_inf_nan=False)
    c2_stacks: int = Field(default=0, ge=0, le=len(C2_CRIT_DAMAGE) - 1, strict=True)
    c4_ready: bool = Field(default=True, strict=True)
    # 上一次重击使功率达到上限、尚未切换为功率过载时开始的重击：切换相对本次首跳的帧（按帧战斗设置，结算后清除）。
    overdrive_switch: int | None = Field(default=None, strict=True)
