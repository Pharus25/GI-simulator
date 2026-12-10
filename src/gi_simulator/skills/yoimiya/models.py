"""宵宫的持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, YOIMIYA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class YoimiyaState(OwnedCharacterState):
    """宵宫的战斗状态：庭火焰硝、袖火百景图层数、琉金火光与爆炸冷却。"""
    owner: ClassVar[CharacterIdentity] = YOIMIYA
    source_id: CharacterId = YOIMIYA.character_id
    skill_active: bool = False
    skill_level: int | None = Field(default=None, strict=True, ge=1, le=15)
    a1_stacks: int = Field(default=0, strict=True, ge=0, le=10)
    aurous_blaze_active: bool = False
    aurous_blaze_icd_ready: bool = True
    aurous_blaze_level: int = Field(default=10, strict=True, ge=1, le=15)
    battle_managed: bool = False


class YoimiyaInputs(StrictModel):
    """宵宫动作级显式输入：六命额外炽焰箭触发确认（按帧战斗由适配器按 50% 概率抽样）。"""
    c6_extra_arrow: bool = False


class YoimiyaHitInputs(StrictModel):
    """宵宫逐段显式输入：按帧战斗在放箭锁面板帧采样庭火焰硝状态；None 时按当前状态判断。"""
    blazing_arrow: bool | None = None
