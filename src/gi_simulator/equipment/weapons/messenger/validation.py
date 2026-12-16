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
        f'重击若命中要害，则额外造成{values[0]}攻击力的伤害，该伤害必定暴击。此效果每10秒只能触发一次。',
    )
    return [_number(value) for value in values]
