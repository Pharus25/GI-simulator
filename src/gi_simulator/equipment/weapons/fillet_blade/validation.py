"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        f'攻击命中时，有50%的概率对单个敌人造成{values[0]}攻击力的伤害。该效果每{values[1]}秒只能触发一次。',
    )
    return [_number(value) for value in values]
