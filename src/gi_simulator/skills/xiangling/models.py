"""香菱的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, XIANGLING
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class XianglingState(OwnedCharacterState):
    """香菱状态。

    ``guoba_active`` / ``guoba_level``：锅巴在场及召唤时的战技最终等级；
    ``pyronado_active`` / ``pyronado_level``：旋火轮存在及施放时的爆发最终等级；
    ``implosion``：敌人身上有二命内爆效果（爆炸前不再施加）；
    ``chili_pickup``：锅巴消失时是否由当前场上角色拾取辣椒（按帧战斗自动拾取；关闭可与 gcsim 默认一致）。
    """
    owner: ClassVar[CharacterIdentity] = XIANGLING
    source_id: CharacterId = XIANGLING.character_id
    guoba_active: bool = Field(default=False, strict=True)
    guoba_level: int = Field(default=10, ge=1, le=15, strict=True)
    pyronado_active: bool = Field(default=False, strict=True)
    pyronado_level: int = Field(default=10, ge=1, le=15, strict=True)
    implosion: bool = Field(default=False, strict=True)
    # 六命：旋火轮的第一次伤害时开始全队火伤加成（gcsim 在旋火轮开始时施加，晚于锁面板）。
    c6_pending: bool = Field(default=False, strict=True)
    chili_pickup: bool = Field(default=True, strict=True)
