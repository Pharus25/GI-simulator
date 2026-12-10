"""阿罗夏的持久状态与显式输入；无时钟，印记、猎者之准与爆发的到期由调用方或按帧适配器推进。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, ALYOSHA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class AlyoshaState(OwnedCharacterState):
    """阿罗夏状态。

    ``mark``：敌人处于「弋猎印记」（单目标）；``precision``：「猎者之准」层数（0 表示未处于猎者之准，六命至多 2 层）；
    ``skill_level``：元素战技的最终等级（猎者之准攻击力按此等级，施放战技或声明天赋等级的动作时更新）；``field``：
    「守猎进踞」持续中；``radiance``：阿罗夏当前的辉映状态，显式接口由调用方设置，按帧战斗从元素系统同步。
    """
    owner: ClassVar[CharacterIdentity] = ALYOSHA
    source_id: CharacterId = ALYOSHA.character_id
    mark: bool = Field(default=False, strict=True)
    precision: int = Field(default=0, ge=0, le=2, strict=True)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    field: bool = Field(default=False, strict=True)
    radiance: Literal['none', 'stellar_conduct', 'stellar_swirl'] = 'none'


class AlyoshaInputs(StrictModel):
    """``defer``：命中时不结算弋猎印记，由按帧适配器在命中后 6 帧结算（gcsim）。"""
    defer: bool = Field(default=False, strict=True)
