"""Checks against the upstream equipment record."""
from ..validation import check_description


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2 or not all(v.endswith('%') for v in values):
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, f'生命值提升{values[0]}。此外，基于装备该武器的角色生命值上限的{values[1]}，获得攻击力加成。')
    return [_number(value) for value in values]
