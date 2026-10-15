"""Pydantic models for simulator-specific inputs and outputs."""

from enum import Enum
from typing import Dict, List, Optional

from enka.enums.gi import Element
from enka.models.gi import Character
from pydantic import BaseModel, ConfigDict, Field, field_validator


class ScalingStat(str, Enum):
    ATTACK = "attack"  # 攻击力
    HP = "hp"  # 生命值
    DEFENSE = "defense"  # 防御力


class Reaction(str, Enum):
    VAPORIZE = "vaporize"  # 蒸发
    MELT = "melt"  # 融化


class StrictModel(BaseModel):
    # 禁止未声明字段，并在赋值时重新校验数据。
    model_config = ConfigDict(extra="forbid", validate_assignment=True)


def _parse_element(value):
    """Accept readable lower-case names and convert them to Enka Element values."""
    if isinstance(value, Element) or not isinstance(value, str):
        return value
    normalized = value.casefold()
    for element in Element:
        if normalized in {element.name.casefold(), element.value.casefold()}:
            return element
    return value


class Skill(StrictModel):
    name: str  # 技能或伤害段名称
    scaling_stat: ScalingStat = ScalingStat.ATTACK  # 技能倍率所依赖的属性
    multiplier: float = Field(ge=0, description="技能倍率，例如 2.5 表示 250%")  # 技能倍率
    element: Element  # 伤害元素；Element.NONE 表示物理伤害

    @field_validator("element", mode="before")
    @classmethod
    def normalize_element(cls, value):
        return _parse_element(value)


class Buff(StrictModel):
    """通用队伍增益；百分比数值使用小数表示，例如 0.2 表示 20%。"""

    name: str  # 增益名称，便于识别来源
    attack_percent: float = 0  # 攻击力百分比加成
    flat_attack: float = Field(default=0, ge=0)  # 固定攻击力加成
    hp_percent: float = 0  # 生命值百分比加成
    flat_hp: float = Field(default=0, ge=0)  # 固定生命值加成
    defense_percent: float = 0  # 防御力百分比加成
    flat_defense: float = Field(default=0, ge=0)  # 固定防御力加成
    elemental_mastery: float = Field(default=0, ge=0)  # 元素精通加成
    crit_rate: float = 0  # 暴击率加成
    crit_damage: float = 0  # 暴击伤害加成
    damage_bonus: float = 0  # 全伤害加成
    elemental_damage_bonus: Dict[Element, float] = Field(default_factory=dict)  # 按元素区分的伤害加成；Element.NONE 表示物理
    all_elemental_damage_bonus: float = 0  # 对所有元素伤害生效的加成
    resistance_shred: float = 0  # 敌人抗性降低，使用小数表示
    defense_shred: float = Field(default=0, ge=0, le=1)  # 敌人防御降低比例，范围 0 到 1
    reaction_bonus: float = 0  # 增幅反应伤害加成

    @field_validator("elemental_damage_bonus", mode="before")
    @classmethod
    def normalize_element_bonus_keys(cls, value):
        if isinstance(value, dict):
            return {_parse_element(element): bonus for element, bonus in value.items()}
        return value


class Team(StrictModel):
    buffs: List[Buff] = Field(default_factory=list)  # 队伍提供的增益列表


class Enemy(StrictModel):
    level: int = Field(default=90, ge=1, le=100)  # 敌人等级，用于防御区计算
    resistance: float = Field(default=0.1, ge=-1, le=10)  # 敌人对应伤害类型的抗性


class SimulationRequest(StrictModel):
    character: Character  # 直接使用 Enka 的角色模型，包含装备和战斗属性
    skill: Skill  # 本次计算的技能或伤害段
    team: Team = Field(default_factory=Team)  # 队伍及其增益
    enemy: Enemy = Field(default_factory=Enemy)  # 受击敌人属性
    reaction: Optional[Reaction] = None  # 显式指定蒸发/融化；不指定则不计算反应


class DamageBreakdown(StrictModel):
    scaling_stat: ScalingStat  # 技能倍率使用的属性
    scaling_stat_value: float  # 应用队伍增益后的属性值
    skill_multiplier: float  # 技能倍率
    raw_damage: float  # 属性值乘技能倍率后的基础伤害
    damage_bonus_multiplier: float  # 增伤区最终倍率
    reaction_multiplier: float  # 反应区最终倍率
    defense_multiplier: float  # 敌人防御区最终倍率
    resistance_multiplier: float  # 敌人抗性区最终倍率


class DamageResult(StrictModel):
    non_critical: float  # 未暴击伤害
    critical: float  # 暴击伤害
    expected: float  # 按有效暴击率加权的期望伤害
    effective_crit_rate: float  # 计算后采用的暴击率，最高为 100%
    effective_crit_damage: float  # 计算后采用的暴击伤害
    breakdown: DamageBreakdown  # 伤害计算各乘区分解
