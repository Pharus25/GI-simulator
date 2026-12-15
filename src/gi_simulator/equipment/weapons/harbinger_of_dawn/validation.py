"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        f'生命值高于90%时，暴击率提升{values[0]}。',
    )
    return [_number(value) for value in values]
