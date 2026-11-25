"""One damage component of a skill."""
from enka.enums.gi import Element
from pydantic import Field, field_validator, model_validator

from .base import StrictModel, parse_element, percent_to_ratio
from gi_simulator.catalog.references import CharacterId
from .enums import ScalingStat, Reaction
from .artifacts import DamageType
from .constellations import LevelMode


class SkillSource(StrictModel):
    character_id: CharacterId
    character_key: str
    key: str
    level: int = Field(default=10, strict=True, ge=1, le=15)
    level_mode: LevelMode = 'base'


class Skill(StrictModel):
    source: SkillSource | None = None
    name: str  # 技能或伤害段名称
    damage_type: DamageType | None = None
    scaling_stat: ScalingStat = ScalingStat.ATTACK  # 技能倍率所依赖的属性
    multiplier: float = Field(ge=0, description="技能倍率以百分数输入，例如 250 表示 250%")  # 技能倍率
    element: Element  # 伤害元素；Element.NONE 表示物理伤害
    reaction_damage: Reaction | None = None
    verdant_dew_cost: int = Field(default=0, ge=0, le=3, strict=True)
    # 固定伤害（绝对值）：结算方式同剧变反应，只受敌人抗性影响，不计防御、增伤与暴击（例如海染砗磲的海染泡沫）。
    fixed_damage: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    # 具有夜魂性质的伤害（如纳塔角色夜魂加持中的攻击）；欧洛伦突破一等机制据此判断。
    nightsoul: bool = False

    @model_validator(mode='after')
    def reaction_kind(self):
        from gi_simulator.data.reaction_rules import VARIANTS
        if self.reaction_damage is not None and self.reaction_damage not in VARIANTS:
            raise ValueError('reaction_damage requires a lunar or stellar reaction')
        if self.fixed_damage is not None and (self.reaction_damage is not None or self.multiplier):
            raise ValueError('Fixed damage cannot combine with a multiplier or reaction damage')
        if self.verdant_dew_cost and self.reaction_damage != Reaction.LUNAR_BLOOM:
            raise ValueError('Verdant Dew can only be consumed by Lunar-Bloom damage')
        return self

    @field_validator("multiplier", mode="before")
    @classmethod
    def multiplier_percent_to_ratio(cls, value):
        return percent_to_ratio(value)

    @field_validator("element", mode="before")
    @classmethod
    def normalize_element(cls, value):
        return parse_element(value)
