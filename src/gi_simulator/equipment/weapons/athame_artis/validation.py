"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description
from .definition import SELF_DURATION, RITE_BONUS_PERCENT


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 3)
    check_description(
        entry,
        f'元素爆发造成的暴击伤害提升{values[0]}；元素爆发命中敌人时，将获得「白昼之刃」效果：'
        f'攻击力提升{values[1]}，除装备者以外，队伍中附近的当前场上角色攻击力提升{values[2]}，'
        f'持续{SELF_DURATION}秒。\n此外，队伍拥有「魔导·秘仪」效果时，「白昼之刃」的效果额外提升'
        f'{RITE_BONUS_PERCENT}%。装备者处于队伍后台时，依然能触发上述效果。',
    )
    return parsed
