"""Enemy attributes used in damage calculations."""
from pydantic import Field, field_validator

from .base import StrictModel, _percent_to_ratio


class Enemy(StrictModel):
    level: int = Field(default=90, ge=1)  # 敌人等级，用于防御区计算
    resistance: float = Field(
        default=10, ge=-1, le=10, validate_default=True
    )  # 敌人对应伤害类型的抗性，以百分数输入

    @field_validator("resistance", mode="before")
    @classmethod
    def resistance_percent_to_ratio(cls, value):
        return _percent_to_ratio(value)
