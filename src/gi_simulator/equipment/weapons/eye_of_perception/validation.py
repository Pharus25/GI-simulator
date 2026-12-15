"""昭心：校验上游精炼描述与参数。"""
from ..validation import check_description


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        '普通攻击与重击命中时，有50%几率发射一枚昭心法球，造成{values[0]}攻击力伤害，至多在敌人之间弹射4次。'
        '该效果每{values[1]}秒至多触发一次。'.format(values=values),
    )
    return [_number(value) for value in values]
