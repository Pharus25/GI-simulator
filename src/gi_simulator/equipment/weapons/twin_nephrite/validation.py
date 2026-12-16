"""甲级宝珏被动参数与描述校验。"""
from ..validation import check_description

# r1 描述：击败敌人后的15秒内，移动速度和攻击力提升12%。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, '击败敌人后的15秒内，移动速度和攻击力提升{values[0]}。'.format(values=values))
    return [_number(value) for value in values]
