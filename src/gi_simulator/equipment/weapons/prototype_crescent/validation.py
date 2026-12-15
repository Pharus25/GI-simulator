"""试作澹月被动参数与描述校验。"""
from ..validation import check_description

# r1 描述：重击若命中要害，则提升10%移动速度与36%攻击力，持续10秒。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        f'重击若命中要害，则提升10%移动速度与{values[0]}攻击力，持续10秒。',
    )
    return [_number(value) for value in values]
