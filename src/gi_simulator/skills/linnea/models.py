"""莉奈娅的持久状态；无时钟，形态与窗口到期由调用方或按帧适配器推进。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, LINNEA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class LinneaState(OwnedCharacterState):
    """莉奈娅状态。

    ``lumi_active``：露米是否在场；``lumi_form``：当前形态（``'super'`` 超厉害形态 / ``'ultimate'`` 究极厉害形态，即投喂中、百万吨重锤命中前，露米不进行周期攻击 / ``'normal'`` 普通厉害形态）；
    ``lumi_attack_index``：超厉害形态下一次攻击在三次一轮中的序号（0~2，序号 2 在有月笼时为加力重锤）；``can_feed``：全队上一个动作是否为莉奈娅战技 ``skill``（按帧战斗中还须在战技动作结束后 30 帧内）；
    ``moondrift``：附近是否存在月笼（按帧战斗由适配器同步，显式接口可由调用方设置）；
    ``skill_level``：露米周期攻击使用的战技最终等级；``catalog_stacks``：一命「历览编录」层数（0~18）；
    ``c2_active``：二命月笼谐奏 8 秒窗口；``c4_active``：四命月笼谐奏 5 秒窗口；
    ``megaton_pending``：内部标记，区分本次直接月结晶命中是否为百万吨重锤。
    """
    owner: ClassVar[CharacterIdentity] = LINNEA
    source_id: CharacterId = LINNEA.character_id
    lumi_active: bool = Field(default=False, strict=True)
    lumi_form: Literal['super', 'ultimate', 'normal'] = 'super'
    lumi_attack_index: int = Field(default=0, strict=True, ge=0, le=2)
    can_feed: bool = Field(default=False, strict=True)
    moondrift: bool = Field(default=False, strict=True)
    skill_level: int = Field(default=10, strict=True, ge=1, le=15)
    catalog_stacks: int = Field(default=0, strict=True, ge=0, le=18)
    c2_active: bool = Field(default=False, strict=True)
    c4_active: bool = Field(default=False, strict=True)
    megaton_pending: bool = Field(default=False, strict=True)
