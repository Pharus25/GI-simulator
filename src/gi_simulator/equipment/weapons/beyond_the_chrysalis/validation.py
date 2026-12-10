"""Checks against the upstream equipment record."""
import re
from ..validation import check_description
from .definition import DEVOTION_NAME, DEFIANCE_NAME, PLENTY_NAME, EFFECT_DURATION, ENERGY_INTERVAL


def validate_passive(entry, rank):
    values = entry['values']
    if (not isinstance(values, list) or len(values) != 4 or not all(re.fullmatch(r'\d+(?:\.\d+)?%', v) for v in values[:2])
            or not all(re.fullmatch(r'\d+(?:\.\d+)?', v) for v in values[2:])):
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, '装备者每次施放元素战技或元素爆发时，将按照以下顺序，依次获得以下三种效果中的一种：\n'
                             f'{DEVOTION_NAME}：装备者的暴击伤害提升{values[0]}，持续{EFFECT_DURATION}秒；\n'
                             f'{DEFIANCE_NAME}：装备者造成的星扩散反应伤害提升{values[1]}，持续{EFFECT_DURATION}秒；\n'
                             f'{PLENTY_NAME}：为装备者恢复{values[2]}点元素能量，每{ENERGY_INTERVAL}秒至多通过这种方式恢复{values[3]}点元素能量。\n'
                             '装备者退场时，将移除上述效果，并重置其顺序。')
    return [float(values[0][:-1]), float(values[1][:-1]), float(values[2]), float(values[3])]
