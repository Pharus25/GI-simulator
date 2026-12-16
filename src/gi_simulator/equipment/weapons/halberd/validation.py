"""钺矛被动参数与描述校验。"""
from ..validation import check_description

# r1 描述：对普通攻击命中的敌人造成160%攻击力的额外伤害。该效果每10秒只能触发一次。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        '对普通攻击命中的敌人造成{values[0]}攻击力的额外伤害。该效果每10秒只能触发一次。'.format(values=values),
    )
    return [_number(value) for value in values]
