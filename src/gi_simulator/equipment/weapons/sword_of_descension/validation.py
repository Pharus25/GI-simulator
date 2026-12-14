"""降临之剑被动参数与描述校验。"""
from ..validation import check_description

# r1 描述：仅在以下平台生效：\n"PlayStation®"\n普通攻击与重击命中敌人后有50%概率在小范围内造成200%攻击力的伤害。该效果每10秒只能触发一次；此外，旅行者装备降临之剑时，攻击力提升66点。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 3:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        '仅在以下平台生效：\n"PlayStation®"\n'
        '普通攻击与重击命中敌人后有{values[0]}概率在小范围内造成{values[1]}攻击力的伤害。'
        '该效果每10秒只能触发一次；此外，旅行者装备降临之剑时，攻击力提升{values[2]}点。'.format(values=values),
    )
    return [_number(value) for value in values]
