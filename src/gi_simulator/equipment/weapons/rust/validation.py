"""弓藏被动参数与描述校验。"""
from ..validation import check_description

# r1 描述：普通攻击造成的伤害提升40%，重击造成的伤害下降10%。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        f'普通攻击造成的伤害提升{values[0]}，重击造成的伤害下降10%。',
    )
    return [_number(value) for value in values]
