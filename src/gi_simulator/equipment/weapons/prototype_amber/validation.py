"""Checks against the upstream equipment record."""
import re
from ..validation import check_description
from .definition import DURATION, INTERVAL


def validate_passive(entry, rank):
    values = entry['values']
    if (not isinstance(values, list) or len(values) != 2 or not re.fullmatch(r'\d+(?:\.\d+)?', values[0])
            or not re.fullmatch(r'\d+(?:\.\d+)?%', values[1])):
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, f'施放元素爆发后{DURATION}秒内，每{INTERVAL}秒恢复{values[0]}点元素能量，队伍中的所有角色每{INTERVAL}秒恢复{values[1]}生命值。')
    return [float(values[0]), float(values[1][:-1])]
