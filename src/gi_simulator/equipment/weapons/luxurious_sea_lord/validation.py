"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：元素爆发造成的伤害提升12%。元素爆发命中敌人时，有100%概率召唤大鲔冲击，造成100%攻击力的范围伤害。该效果每15秒至多触发一次。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        "元素爆发造成的伤害提升{values[0]}。元素爆发命中敌人时，有100%概率召唤大鲔冲击，造成{values[1]}攻击力的范围伤害。该效果每15秒至多触发一次。".format(
            values=values
        ),
    )
    return [_number(value) for value in values]
