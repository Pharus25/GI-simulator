"""白铁大剑与反曲弓被动参数与描述校验。"""
from ..validation import check_description

# r1 描述：击败敌人时，恢复8%生命值。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, '击败敌人时，恢复{values[0]}生命值。'.format(values=values))
    return [_number(value) for value in values]
