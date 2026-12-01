"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：防御力提高20%。装备者施放元素战技后的5秒内，月结晶反应伤害提升64%。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, "防御力提高{values[0]}。装备者施放元素战技后的5秒内，月结晶反应伤害提升{values[1]}。".format(values=values))
    return [_number(value) for value in values]  # 防御力与月结晶增伤均为百分点
