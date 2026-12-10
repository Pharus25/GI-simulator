"""魈的持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, XIAO
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import A1_MAX_STACKS, A4_MAX_STACKS


class XiaoState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = XIAO
    source_id: CharacterId = XIAO.character_id
    burst_active: bool = False
    burst_level: int = Field(default=10, strict=True, ge=1, le=15)
    a1_stacks: int = Field(default=0, strict=True, ge=0, le=A1_MAX_STACKS)
    a4_stacks: int = Field(default=0, strict=True, ge=0, le=A4_MAX_STACKS)
    c6_active: bool = False
    # 按帧战斗由适配器接管突破四延迟叠层（第 15 帧），显式接口则在战技动作后即时叠加。
    battle_managed: bool = False


class XiaoInputs(StrictModel):
    # 单目标引擎默认 1；用于显式声明下落攻击命中的敌人数（>=2 时触发六命）。
    plunge_targets: int = Field(default=1, strict=True, ge=1)
