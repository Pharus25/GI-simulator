"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：普通攻击命中敌人后的5秒内，元素战技造成的伤害提升20%；元素战技命中敌人后的5秒内，普通攻击造成的伤害提升20%。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        '普通攻击命中敌人后的5秒内，元素战技造成的伤害提升{values[0]}；'
        '元素战技命中敌人后的5秒内，普通攻击造成的伤害提升{values[1]}。'.format(values=values),
    )
    return [_number(value) for value in values]
