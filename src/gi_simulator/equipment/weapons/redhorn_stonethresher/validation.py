"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 2)
    check_description(
        entry,
        f'防御力提高{values[0]}；普通攻击与重击造成的伤害值提高，提高数值相当于防御力的{values[1]}。',
    )
    return parsed
