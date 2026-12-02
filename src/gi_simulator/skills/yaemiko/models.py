"""八重神子的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, YAEMIKO
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class YaeMikoState(OwnedCharacterState):
    """``sakura``：存在的杀生樱槽位，按创造先后排列（每株对应持续效果 ``yaemiko.sakura_<槽位>``）；``pending``：已施放、
    尚未出现的杀生樱槽位（按帧战斗中杀生樱在第 34 帧出现，届时才摧毁多出的最早一株，gcsim 同）；
    ``skill_level``：最近一次创造杀生樱时的战技最终等级（落雷按它结算）；``thunderbolts``：最近一次爆发降下的天狐霆雷数。

    以下只用于启示版（``PartyMember.revelation``）：``charged``：队伍触发超导 / 星超导后的强化资格（8 秒）；
    ``revelation_ready``：强化落雷不在 2.5 秒限频中；``enhanced``：本次落雷为强化落雷（命中后清除）；
    ``c4_ready``：四命回能不在 5 秒限频中；``radiance``：八重神子当前的辉映状态，显式接口由调用方设置，按帧战斗从
    元素系统同步。"""
    owner: ClassVar[CharacterIdentity] = YAEMIKO
    source_id: CharacterId = YAEMIKO.character_id
    sakura: list[int] = Field(default_factory=list, max_length=3)
    pending: list[int] = Field(default_factory=list, max_length=3)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    thunderbolts: int = Field(default=0, ge=0, le=3, strict=True)
    charged: bool = Field(default=False, strict=True)
    revelation_ready: bool = Field(default=True, strict=True)
    enhanced: bool = Field(default=False, strict=True)
    c4_ready: bool = Field(default=True, strict=True)
    radiance: Literal['none', 'stellar_conduct', 'stellar_swirl'] = 'none'


class YaeMikoInputs(StrictModel):
    """``defer``：施放战技时杀生樱暂不出现（记入 ``pending``），由按帧适配器在第 34 帧使其出现。"""
    defer: bool = Field(default=False, strict=True)
