"""One damage component of a skill."""
from enka.enums.gi import Element
from pydantic import Field, field_validator

from .base import StrictModel, _parse_element, _percent_to_ratio
from .enums import ScalingStat
from .artifacts import DamageType


class Skill(StrictModel):
    name: str  # 技能或伤害段名称
    damage_type: DamageType | None = None
    scaling_stat: ScalingStat = ScalingStat.ATTACK  # 技能倍率所依赖的属性
    multiplier: float = Field(ge=0, description="技能倍率以百分数输入，例如 250 表示 250%")  # 技能倍率
    element: Element  # 伤害元素；Element.NONE 表示物理伤害

    @field_validator("multiplier", mode="before")
    @classmethod
    def multiplier_percent_to_ratio(cls, value):
        return _percent_to_ratio(value)

    @field_validator("element", mode="before")
    @classmethod
    def normalize_element(cls, value):
        return _parse_element(value)
