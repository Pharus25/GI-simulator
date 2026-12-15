"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：施放元素战技后，普通攻击和重击造成的伤害提高8%。该效果持续12秒，最多叠加2层。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, "施放元素战技后，普通攻击和重击造成的伤害提高{values[0]}。该效果持续12秒，最多叠加2层。".format(values=values))
    return [_number(value) for value in values]  # 百分比以百分点返回，例如 '60%' -> 60.0
