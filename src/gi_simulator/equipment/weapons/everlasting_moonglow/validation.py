"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description
from .definition import WINDOW_DURATION, ENERGY, ENERGY_INTERVAL


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 2)
    check_description(entry, f'治疗加成提升{values[0]}；普通攻击造成的伤害增加，增加值为装备该武器的角色生命值上限的{values[1]}。'
                             f'在施放元素爆发后的{WINDOW_DURATION}秒内，普通攻击命中敌人时恢复{ENERGY}点元素能量，'
                             f'每{ENERGY_INTERVAL}秒至多通过这种方式恢复一次元素能量。')
    return parsed
