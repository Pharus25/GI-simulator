"""Checks against the upstream equipment record."""
import re
from ..validation import check_description
from .definition import MAX_STACKS, STACK_NAME, WINDOW_DURATION, WINDOW_NAME


def validate_passive(entry, rank):
    values = entry['values']
    patterns = (r'\d+(?:\.\d+)?%', r'\d+', r'\d+', r'\d+(?:\.\d+)?%')
    if (not isinstance(values, list) or len(values) != len(patterns)
            or not all(re.fullmatch(p, v) for p, v in zip(patterns, values))):
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        f'暴击伤害提升{values[0]}。施放元素战技时，装备者获得「{WINDOW_NAME}」效果：元素精通提升{values[1]}点，'
        f'持续{WINDOW_DURATION}秒；持续期间，队伍中附近的角色触发元素反应时，装备者还会获得一层「{STACK_NAME}」，'
        f'使元素精通进一步提升{values[2]}点，该效果至多叠加{MAX_STACKS}层，持续至「{WINDOW_NAME}」效果结束或再次施放元素战技。\n'
        f'辉映·星超导：每层「{STACK_NAME}」还会使装备者造成的星超导反应伤害的暴击伤害提升{values[3]}。\n'
        '装备者处于队伍后台时，依然能触发上述效果。',
    )
    return [float(value.removesuffix('%')) for value in values]
