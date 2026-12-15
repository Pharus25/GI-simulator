"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：普通攻击造成的伤害提升16%，重击造成的伤害提升12%。当装备该武器的角色元素能量等于100%时，这个效果提升100%。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        '普通攻击造成的伤害提升{values[0]}，重击造成的伤害提升{values[1]}。'
        '当装备该武器的角色元素能量等于100%时，这个效果提升100%。'.format(values=values),
    )
    return [_number(value) for value in values]
