"""雪葬的星银被动参数与描述校验。"""
from ..validation import check_description
from .definition import COOLDOWN

# r1 描述：普通攻击与重击命中敌人时，有60%概率在敌人上方生成恒冰晶核并坠落，造成80%攻击力的范围伤害。若敌人处于冰元素影响下，则造成200%攻击力的伤害。该效果每10秒至多触发一次。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 3:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        f'普通攻击与重击命中敌人时，有{values[0]}概率在敌人上方生成恒冰晶核并坠落，造成{values[1]}攻击力的范围伤害。'
        f'若敌人处于冰元素影响下，则造成{values[2]}攻击力的伤害。该效果每{COOLDOWN}秒至多触发一次。',
    )
    return [_number(value) for value in values]  # 百分比以百分点返回，例如 '60%' -> 60.0
