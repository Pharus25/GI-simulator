"""白术的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, BAIZHU
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class BaizhuState(OwnedCharacterState):
    """``pulse`` / ``burst_level``：脉摄宣明与施放时的爆发等级；``skill_level``：最近一次战技等级；``c2_ready``：二命限频。"""
    owner: ClassVar[CharacterIdentity] = BAIZHU
    source_id: CharacterId = BAIZHU.character_id
    pulse: bool = Field(default=False, strict=True)
    burst_level: int = Field(default=10, ge=1, le=15, strict=True)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    c2_ready: bool = Field(default=True, strict=True)
    # 按帧战斗：无郁稠密的护盾被击破后已治疗并释放灵气脉，下一次刷新只生成新护盾（gcsim：刷新时无护盾可到期）。
    shield_broken: bool = Field(default=False, strict=True)
