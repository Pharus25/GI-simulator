"""旅行者（冰）的持久状态与显式输入。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, TRAVELERCRYO
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState

Radiance = Literal['none', 'stellar_conduct', 'stellar_swirl']
FROSTGLOW_MAX = 8
ICEPOINT_MAX = 3


class TravelerCryoState(OwnedCharacterState):
    """旅行者（冰）状态。

    ``radiance`` 为当前辉映状态：显式接口由调用方设置，按帧战斗从元素系统同步。
    ``frostglow`` 为寒辉层数（上限 8）；``icepoint`` 为重击·真月「冰点」层数（上限 3）。
    ``c2_targets`` 记录二命加精通的受影响角色 ID 及是否已升级为 120 精通。
    """
    owner: ClassVar[CharacterIdentity] = TRAVELERCRYO
    source_id: CharacterId = TRAVELERCRYO.character_id
    radiance: Radiance = 'none'
    skill_active: bool = Field(default=False, strict=True)
    skill_level: int = Field(default=10, strict=True, ge=1, le=15)
    frostglow: int = Field(default=0, strict=True, ge=0, le=FROSTGLOW_MAX)
    c1_ready: bool = Field(default=True, strict=True)
    c2_targets: dict[int, bool] = Field(default_factory=dict)
    c6_bonus: float = Field(default=0.0, ge=0.0, allow_inf_nan=False)
    true_moon_enabled: bool = Field(default=True, strict=True)
    icepoint: int = Field(default=0, strict=True, ge=0, le=ICEPOINT_MAX)
    icepoint_ready: bool = Field(default=True, strict=True)
    true_moon_ready: bool = Field(default=True, strict=True)


class TravelerCryoInputs(StrictModel):
    defer_burst_spawn: bool = False
