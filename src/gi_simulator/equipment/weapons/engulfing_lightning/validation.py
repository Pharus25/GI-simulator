"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：攻击力获得提升，提升程度相当于元素充能效率超出100%部分的28%，至多通过这种方式提升80%。施放元素爆发后的12秒内，元素充能效率提升30%。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 3:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, "攻击力获得提升，提升程度相当于元素充能效率超出100%部分的{values[0]}，至多通过这种方式提升{values[1]}。施放元素爆发后的12秒内，元素充能效率提升{values[2]}。".format(values=values))
    return [_number(value) for value in values]
