"""赛索斯的持久状态与逐段显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, SETHOS
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class SethosState(OwnedCharacterState):
    """显式接口不推进时间：各状态由调用方用 ``expire_sethos`` 结束（或恢复可用）。"""
    owner: ClassVar[CharacterIdentity] = SETHOS
    source_id: CharacterId = SETHOS.character_id
    burst_active: bool = False  # 寂想瞑影
    burst_level: int = Field(default=10, strict=True, ge=1, le=15)
    # 本次战技是否还能触发恢复能量。
    skill_refund_ready: bool = False
    # 突破四「热砂炫影」与其间贯影箭已命中的次数。
    hot_sand: bool = True
    hot_sand_hits: int = Field(default=0, strict=True, ge=0, le=4)
    # 二命三种条件各自的层。
    c2_consume: bool = False
    c2_regain: bool = False
    c2_burst: bool = False
    c6_ready: bool = True
    battle_managed: bool = False


class SethosHitInputs(StrictModel):
    """箭矢出手帧采样的状态与施放时计入的能量；None 时按当前状态判断。"""
    dusk_bolt: bool | None = None
    hot_sand: bool | None = None
    counted_energy: float | None = Field(default=None, ge=0, le=20, allow_inf_nan=False)
