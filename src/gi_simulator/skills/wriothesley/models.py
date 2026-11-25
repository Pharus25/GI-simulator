"""莱欧斯利的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, WRIOTHESLEY
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class WriothesleyState(OwnedCharacterState):
    """``chilling``：寒烈的惩裁；``chilling_extended``：本次已被一命延长；``edict`` / ``edict_window``：检偿之敕层数与
    攻击力加成窗口（施放战技起 10 秒）；``drain_ready``：0.1 秒扣血间隔；``rebuke_ready``：恩典之诫间隔已过
    （突破一 5 秒、一命 2.5 秒）；``c1_rebuke``：一命第五段斥逐拳给予的恩典之诫；``vaulting``：当前重击为惩戒·凌跃拳
    （每次重击施放时重新确定）；``vaulting_heal``：本次惩戒·凌跃拳的治疗尚未结算；``burst_edict``：最近一次爆发施放时锁定的二命层数；``c4_active`` / ``c4_party``：
    四命攻速窗口。"""
    owner: ClassVar[CharacterIdentity] = WRIOTHESLEY
    source_id: CharacterId = WRIOTHESLEY.character_id
    chilling: bool = Field(default=False, strict=True)
    chilling_extended: bool = Field(default=False, strict=True)
    edict: int = Field(default=0, ge=0, le=5, strict=True)
    edict_window: bool = Field(default=False, strict=True)
    drain_ready: bool = Field(default=True, strict=True)
    rebuke_ready: bool = Field(default=True, strict=True)
    c1_rebuke: bool = Field(default=False, strict=True)
    vaulting: bool = Field(default=False, strict=True)
    vaulting_heal: bool = Field(default=False, strict=True)
    burst_edict: int = Field(default=0, ge=0, le=5, strict=True)
    c4_active: bool = Field(default=False, strict=True)
    c4_party: bool = Field(default=False, strict=True)
