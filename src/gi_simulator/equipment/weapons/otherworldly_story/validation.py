"""异世界行记被动参数与描述校验。"""
from ..validation import check_description

# r1 描述：获得元素微粒或元素晶球时，恢复1%生命值。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, '获得元素微粒或元素晶球时，恢复{values[0]}生命值。'.format(values=values))
    return [_number(value) for value in values]
