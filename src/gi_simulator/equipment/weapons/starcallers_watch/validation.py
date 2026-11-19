"""Checks against the upstream equipment record."""
import re
from ..validation import check_description
from .definition import MIRROR_NAME, MIRROR_DURATION, MIRROR_INTERVAL


def validate_passive(entry, rank):
    values = entry['values']
    if (not isinstance(values, list) or len(values) != 2 or not re.fullmatch(r'\d+', values[0])
            or not re.fullmatch(r'\d+(?:\.\d+)?%', values[1])):
        raise ValueError('Expected an Elemental Mastery value and a percentage')
    check_description(entry, f'元素精通提升{values[0]}点。装备者创造护盾后的{MIRROR_DURATION}秒内，获得「{MIRROR_NAME}」效果：'
                             f'队伍中自己的当前场上角色对附近的敌人造成的伤害提升{values[1]}，'
                             f'每{MIRROR_INTERVAL}秒至多获得一次「{MIRROR_NAME}」效果。')
    return [float(values[0]), float(values[1][:-1])]
