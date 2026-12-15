"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：普通攻击与重击命中时，有50%几率生成一个风之眼，持续吸引周围敌人，并对其中的敌人每0.5秒造成40%攻击的伤害。该效果持续4秒，每14秒至多触发一次。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        '普通攻击与重击命中时，有50%几率生成一个风之眼，持续吸引周围敌人，'
        '并对其中的敌人每0.5秒造成{values[0]}攻击的伤害。该效果持续4秒，每{values[1]}秒至多触发一次。'.format(values=values),
    )
    return [_number(value) for value in values]
