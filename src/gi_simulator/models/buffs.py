"""Attribute modifiers for damage and healing."""
from typing import Dict, Literal

from enka.enums.gi import Element
from pydantic import Field, field_validator, model_validator

from .base import StrictModel, parse_element, percent_to_ratio
from .artifacts import DamageType
from .reactions import ReactionModifier


ConversionSource = Literal['attack', 'hp', 'defense', 'elemental_mastery', 'energy_recharge']
ConversionTarget = Literal['flat_attack', 'flat_hp', 'flat_defense', 'elemental_mastery', 'energy_recharge',
                           'crit_rate', 'crit_damage', 'damage_bonus', 'all_elemental_damage_bonus', 'healing_bonus',
                           'elemental_damage_bonus', 'attack_percent', 'hp_percent', 'defense_percent']


class StatConversion(StrictModel):
    """按持有者面板换算的属性（如「攻击力的 8% 转为元素精通」）。

    在其余增益结算出面板后计算一次：来源属性不含任何换算结果，因而不会循环；目标为面板属性时
    另外不含 ``Buff.extra`` 增益（gcsim ``NonExtraStat``），目标为 ``damage_bonus`` 时含（gcsim 结算伤害时读 ``Stat``）。``ratio`` 乘以来源属性得到目标字段的内部数值（百分比字段为比例，如 0.2 表示 20%），
    ``cap`` 为目标字段的上限（同一单位），``None`` 表示不设上限。``threshold`` 先从来源属性中扣除
    （如「元素充能效率超过 100% 的部分」为 ``threshold=1``）。目标为 ``elemental_damage_bonus`` 时需给出 ``element``。
    """
    source: ConversionSource
    target: ConversionTarget
    ratio: float = Field(gt=0, allow_inf_nan=False)
    cap: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    threshold: float = Field(default=0, ge=0, allow_inf_nan=False)
    element: Element | None = None

    @field_validator('element', mode='before')
    @classmethod
    def parse_target_element(cls, value):
        return None if value is None else parse_element(value)

    @model_validator(mode='after')
    def element_target(self):
        if (self.target == 'elemental_damage_bonus') != (self.element is not None):
            raise ValueError('element is required exactly for elemental_damage_bonus conversions')
        return self

    def amount(self, stats) -> float:
        value = max(0.0, stats[self.source] - self.threshold) * self.ratio
        return value if self.cap is None else min(self.cap, value)


class Buff(StrictModel):
    """本次伤害计算的增益或减益；百分比均以百分数输入，例如 20 表示 20%。"""

    name: str  # 增益名称，便于识别来源
    attack_percent: float = 0  # 攻击力百分比加成，按百分数输入
    flat_attack: float = Field(default=0, ge=0)  # 固定攻击力加成
    hp_percent: float = 0  # 生命值百分比加成，按百分数输入
    flat_hp: float = Field(default=0, ge=0)  # 固定生命值加成
    defense_percent: float = 0  # 防御力百分比加成，按百分数输入
    flat_defense: float = Field(default=0, ge=0)  # 固定防御力加成
    elemental_mastery: float = Field(default=0, ge=0)  # 元素精通加成
    energy_recharge: float = 0  # 充能加成，20 表示增加20个百分点
    shield_strength: float = 0  # 护盾强效，百分数输入；按帧战斗在护盾受击时读取受保护角色的数值
    damage_types: list[DamageType] = Field(default_factory=list)  # 空列表不限类型；限定类型时不作用于治疗
    crit_rate: float = 0  # 暴击率加成，按百分数输入
    crit_damage: float = 0  # 暴击伤害加成，按百分数输入
    elemental_crit_damage: Dict[Element, float] = Field(default_factory=dict)
    damage_bonus: float = 0  # 全伤害加成，按百分数输入
    elemental_damage_bonus: Dict[Element, float] = Field(default_factory=dict)  # 各元素伤害加成按百分数输入；Element.NONE 表示物理
    all_elemental_damage_bonus: float = 0  # 全元素伤害加成，按百分数输入
    resistance_shred: float = 0  # 敌人抗性降低，按百分数输入
    elemental_resistance_shred: Dict[Element, float] = Field(default_factory=dict)  # 指定元素减抗
    healing_bonus: float = 0  # 治疗加成，按百分数输入
    incoming_healing_bonus: float = 0  # 受治疗加成，按百分数输入
    defense_shred: float = Field(default=0, ge=0, le=0.9)  # 敌人防御降低，按百分数输入，最高 90%
    defense_ignore: float = Field(default=0, ge=0, le=1)  # 无视敌人防御，按百分数输入（与防御降低相乘）
    reaction_bonus: float = 0  # 增幅反应伤害加成，按百分数输入
    reaction_modifiers: list[ReactionModifier] = Field(default_factory=list)
    conversions: list[StatConversion] = Field(default_factory=list)  # 见 StatConversion；结算面板时换算一次
    # gcsim 的 Extra 属性：按他人或自身面板换算出的增益（纳西妲突破一、砂糖突破二、班尼特爆发等）。
    # 不计入属性换算的来源面板，也不计入 ``non_extra`` 读取的面板（gcsim ``NonExtraStat``）。
    extra: bool = False

    @field_validator(
        "attack_percent",
        "energy_recharge",
        "shield_strength",
        "hp_percent",
        "defense_percent",
        "crit_rate",
        "crit_damage",
        "damage_bonus",
        "all_elemental_damage_bonus",
        "resistance_shred",
        "defense_shred",
        "defense_ignore",
        "reaction_bonus",
        "healing_bonus",
        "incoming_healing_bonus",
        mode="before",
    )
    @classmethod
    def percentage_fields_to_ratio(cls, value):
        """Accept human-readable percentage numbers and store them as ratios."""
        return percent_to_ratio(value)

    @field_validator("elemental_damage_bonus", "elemental_resistance_shred", "elemental_crit_damage", mode="before")
    @classmethod
    def normalize_element_bonus_keys(cls, value):
        if isinstance(value, dict):
            return {
                parse_element(element): percent_to_ratio(bonus)
                for element, bonus in value.items()
            }
        return value
