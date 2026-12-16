"""白缨枪被动参数与描述校验。"""
from ..validation import check_description

# r1 描述：普通攻击造成的伤害提升24%。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, '普通攻击造成的伤害提升{values[0]}。'.format(values=values))
    return [_number(value) for value in values]
