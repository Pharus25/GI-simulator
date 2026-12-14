"""黑剑被动参数与描述校验。"""
from ..validation import check_description

# r1 描述：普通攻击与重击的造成的伤害提升20%；此外，普通攻击与重击暴击时，回复等同于攻击力60%的生命值。该效果每5秒至多发动一次。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        '普通攻击与重击的造成的伤害提升{values[0]}；此外，普通攻击与重击暴击时，'
        '回复等同于攻击力{values[1]}的生命值。该效果每5秒至多发动一次。'.format(values=values),
    )
    return [_number(value) for value in values]
