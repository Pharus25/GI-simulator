"""卡齐娜的持久状态；无时钟，状态到期与按帧节奏由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, KACHINA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class KachinaState(OwnedCharacterState):
    """卡齐娜状态。

    ``blessing``：是否处于夜魂加持；``twirly_active``：冲天转转是否在场；
    ``mounted``：卡齐娜是否正在搭乘冲天转转；``nightsoul``：当前夜魂值（0~60）；
    ``skill_level``：冲天转转独立周期攻击使用的战技最终等级；
    ``a1_active``：突破一「山的回声」12 秒岩伤增益窗口；
    ``field_active``：元素爆发「超级钻钻领域」12 秒存在状态；
    ``c1_energy_ready``：一命结晶/月结晶回能 5 秒冷却就绪；
    ``c6_ready``：六命护盾替换/摧毁岩伤 5 秒冷却就绪。
    """
    owner: ClassVar[CharacterIdentity] = KACHINA
    source_id: CharacterId = KACHINA.character_id
    blessing: bool = Field(default=False, strict=True)
    twirly_active: bool = Field(default=False, strict=True)
    mounted: bool = Field(default=False, strict=True)
    nightsoul: float = Field(default=0.0, ge=0.0, le=60.0)
    skill_level: int = Field(default=10, strict=True, ge=1, le=15)
    a1_active: bool = Field(default=False, strict=True)
    field_active: bool = Field(default=False, strict=True)
    c1_energy_ready: bool = Field(default=True, strict=True)
    c6_ready: bool = Field(default=True, strict=True)
