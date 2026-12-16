"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        f'普通攻击与重击的箭矢若在发射后的0.3秒内击中敌人，则造成的伤害增加{values[0]}；否则，造成的伤害下降10%。',
    )
    return [_number(value) for value in values]
