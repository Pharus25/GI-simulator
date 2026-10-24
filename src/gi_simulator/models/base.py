"""Shared model validation and input conversions."""
from enka.enums.gi import Element
from pydantic import BaseModel, ConfigDict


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


def _percent_to_ratio(value):
    """Convert a numeric percentage (for example 150) to a ratio (1.5)."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return value / 100
    return value
