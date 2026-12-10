"""莱欧斯利的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, WRIOTHESLEY
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class WriothesleyState(OwnedCharacterState):
    """``chilling``：寒烈的惩裁；``chilling_extended``：本次已被一命延长；``edict`` / ``edict_window``：检偿之敕层数与
    攻击力加成窗口（施放战技起 10 秒）；``drain_ready``：0.1 秒扣血间隔；``rebuke_ready``：恩典之诫间隔已过
    （突破一 5 秒、一命 2.5 秒）；``c1_rebuke``：一命第五段斥逐拳给予的恩典之诫；``vaulting``：当前重击为惩戒·凌跃拳
    （每次重击施放时重新确定）；``vaulting_heal``：本次惩戒·凌跃拳的治疗尚未结算；``burst_edict``：最近一次爆发施放时锁定的二命层数；``c4_active`` / ``c4_party``：
    四命攻速窗口。

    以下只用于启示版（``PartyMember.revelation``）：``radiance``：莱欧斯利当前的辉映状态，显式接口由调用方设置，按帧战斗
    从北极星领域同步；``luster``：当前重击为凌跃拳（施放时确定）；``luster_ssc``：本次凌跃拳施放时满足二命 ×1.5；
    ``luster_heal_ready``：凌跃拳治疗不在 2 秒间隔中；``c1_rev_ca`` / ``c1_rev_n5``：一命的下一次凌跃拳 / 强化第五段
    星超导增伤（5 秒）；``c1_rev_carry``：本次动作的主命中已消耗一命增伤，同帧的六命冰锥同样适用；``ca_c2_rev``：本次
    重击施放时满足二命 ×1.3。"""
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
    radiance: Literal['none', 'stellar_conduct', 'stellar_swirl'] = 'none'
    luster: bool = Field(default=False, strict=True)
    luster_ssc: bool = Field(default=False, strict=True)
    luster_heal_ready: bool = Field(default=True, strict=True)
    c1_rev_ca: bool = Field(default=False, strict=True)
    c1_rev_n5: bool = Field(default=False, strict=True)
    c1_rev_carry: bool = Field(default=False, strict=True)
    ca_c2_rev: bool = Field(default=False, strict=True)
