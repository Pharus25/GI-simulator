"""叶洛亚的持久状态；无时钟，状态到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, ILLUGA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class IllugaState(OwnedCharacterState):
    """叶洛亚状态。

    ``song``：处于「魇夜的莺歌」；``stacks``：剩余「夜莺之歌」层数；``construct_budget``：本次爆发还能通过岩元素
    创造物额外获得的层数；``burst_level``：施放元素爆发时的最终技能等级（夜莺之歌比例按此等级）；``c2_counter``：
    二命已消耗但尚未凑满 7 层的计数。``oath``：队伍其他角色处于突破一「执灯之誓」。
    ``constructs``：显式输入，施放元素爆发时场上队伍创造的、本项目未模拟的岩元素创造物数量（如钟离的岩脊；月结晶的
    月笼由 ``ActionRequest.moondrift`` 计入）；莺歌期间新创造的这类岩造物由调用方通过
    ``mechanics.add_construct_stacks`` 计入。
    """
    owner: ClassVar[CharacterIdentity] = ILLUGA
    source_id: CharacterId = ILLUGA.character_id
    song: bool = Field(default=False, strict=True)
    stacks: int = Field(default=0, ge=0, le=36, strict=True)
    construct_budget: int = Field(default=0, ge=0, le=15, strict=True)
    burst_level: int = Field(default=10, ge=1, le=15, strict=True)
    c2_counter: int = Field(default=0, ge=0, le=6, strict=True)
    oath: bool = Field(default=False, strict=True)
    constructs: int = Field(default=0, ge=0, le=3, strict=True)
