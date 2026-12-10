"""Checks against the upstream equipment record."""
import re
from ..validation import check_description


def validate_passive(entry, rank):
    values = entry['values']
    if (not isinstance(values, list) or len(values) != 2 or not re.fullmatch(r'\d+(?:\.\d+)?%', values[0])
            or not re.fullmatch(r'\d+', values[1])):
        raise ValueError('Expected a probability percentage and a cooldown in seconds')
    check_description(entry, f'元素战技造成伤害时，有{values[0]}的概率重置该技能的冷却时间，该效果每{values[1]}秒只能触发一次。')
    return [float(values[0][:-1]), float(values[1])]
