"""黑缨枪被动参数与描述校验。"""
from ..validation import check_description

# r1 描述：对史莱姆类敌人造成的伤害增加40%。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, '对史莱姆类敌人造成的伤害增加{values[0]}。'.format(values=values))
    return [_number(value) for value in values]
