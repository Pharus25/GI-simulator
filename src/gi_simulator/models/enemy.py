"""Enemy attributes used in damage calculations."""
from collections.abc import Mapping
from typing import Annotated

from enka.enums.gi import Element
from pydantic import Field, field_validator, model_validator

from .base import StrictModel, parse_element, percent_to_ratio

Resistance = Annotated[float, Field(ge=-1, le=10, allow_inf_nan=False)]


def parse_resistance_element(value):
    """Element key of a per-element resistance; ``physical`` is accepted for Element.NONE."""
    if isinstance(value, str) and value.strip().casefold() == 'physical':
        return Element.NONE
    element = parse_element(value.strip() if isinstance(value, str) else value)
    if not isinstance(element, Element):
        raise ValueError(f'Unknown resistance element: {value!r}')
    return element


class Enemy(StrictModel):
    level: int = Field(default=110, ge=1)  # 敌人等级，用于防御区计算
    # 不填则没有生命值模型（不会被击败）。填写后伤害会扣血，降到 0 时记为击败。
    hp: Annotated[float, Field(gt=0, allow_inf_nan=False)] | None = None
    # 黑缨枪等「对史莱姆」效果。默认不是史莱姆。
    slime: bool = False
    # 默认抗性（百分数输入）；未在 element_resistance 中单独设置的元素都使用它。
    resistance: Resistance = Field(default=10, validate_default=True)
    # 按元素覆盖的抗性（百分数输入），物理使用 none 或 physical。
    element_resistance: dict[Element, Resistance] = Field(default_factory=dict)

    @model_validator(mode='before')
    @classmethod
    def split_resistance_mapping(cls, data):
        """Accept ``resistance: {"default": 10, "cryo": 50}`` as shorthand for both fields."""
        if isinstance(data, Mapping) and isinstance(data.get('resistance'), Mapping):
            if data.get('element_resistance'):
                raise ValueError('Use either a resistance mapping or element_resistance, not both')
            data = dict(data)
            table = dict(data.pop('resistance'))
            default = table.pop('default', None)
            if default is not None:
                data['resistance'] = default
            data['element_resistance'] = table
        return data

    @field_validator("resistance", mode="before")
    @classmethod
    def resistance_percent_to_ratio(cls, value):
        return percent_to_ratio(value)

    @field_validator("element_resistance", mode="before")
    @classmethod
    def element_resistance_percent_to_ratio(cls, value):
        if not isinstance(value, Mapping):
            return value
        result = {}
        for key, amount in value.items():
            element = parse_resistance_element(key)
            if element in result:
                raise ValueError(f'Duplicate resistance element: {key!r}')
            result[element] = percent_to_ratio(amount)
        return result

    def resistance_for(self, element) -> float:
        """Base resistance (ratio) against damage of ``element``, before shred."""
        return self.element_resistance.get(parse_resistance_element(element), self.resistance)
