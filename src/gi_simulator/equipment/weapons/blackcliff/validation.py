"""黑岩系列武器被动参数与描述校验。"""
from ..validation import check_description

# r1 描述：击败敌人后，攻击力提升12%，持续30秒。该效果至多叠加3层，每层持续时间独立。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, "击败敌人后，攻击力提升{values[0]}，持续30秒。该效果至多叠加3层，每层持续时间独立。".format(values=values))
    return [_number(value) for value in values]
