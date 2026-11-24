"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：元素战技与元素爆发的伤害提高24%。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, "元素战技与元素爆发的伤害提高{values[0]}。".format(values=values))
    return [_number(value) for value in values]
