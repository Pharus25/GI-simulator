"""米卡的持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, MIKA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class MikaState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = MIKA
    source_id: CharacterId = MIKA.character_id

    soulwind_active: bool = False
    skill_level: int = Field(default=10, strict=True, ge=1, le=15)
    detector_stacks: int = Field(default=0, strict=True, ge=0, le=5)
    a4_triggered: bool = False

    eagleplume_active: bool = False
    eagleplume_level: int = Field(default=10, strict=True, ge=1, le=15)
    c4_remaining: int = Field(default=0, strict=True, ge=0, le=5)

    # 显式动作模式下记录处于鹰翎治疗冷却的角色 ID；按帧战斗改由 BattleContext.gate 管理。
    eagleplume_icd_targets: set[int] = Field(default_factory=set)
    battle_managed: bool = False


class MikaInputs(StrictModel):
    """显式动作调用时的多目标输入（按帧单目标战斗默认 0）。"""
    # 点按霜流矢额外命中的敌人数量（超过第 1 名敌人时每名 +1 层侦明）。
    extra_enemies_hit: int = Field(default=0, strict=True, ge=0)
    # 长按冰星信标命中后发射的冰星破片数量（0~3 枚）。
    rimestar_shard_count: int = Field(default=0, strict=True, ge=0, le=3)
