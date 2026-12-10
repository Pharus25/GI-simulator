"""Checks against the upstream equipment record."""
import re
from ..validation import check_description
from .definition import SWIRL_DURATION, SKILL_DURATION, BURST_DURATION


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 3 or not all(re.fullmatch(r'\d+(?:\.\d+)?', v) for v in values):
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, f'触发扩散、星扩散反应后的{SWIRL_DURATION}秒内，元素精通提升{values[0]}点；'
                             f'元素战技命中敌人后的{SKILL_DURATION}秒内，元素精通提升{values[1]}点；'
                             f'元素爆发命中敌人后的{BURST_DURATION}秒内，元素精通提升{values[2]}点。')
    return [float(v) for v in values]
