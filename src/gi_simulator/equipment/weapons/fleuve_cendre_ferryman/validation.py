"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description
from .definition import RECHARGE_DURATION


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 2)
    check_description(entry, f'元素战技暴击率提升{values[0]}；此外，施放元素战技后的{RECHARGE_DURATION}秒内，元素充能效率提升{values[1]}。')
    return parsed
