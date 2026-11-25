"""Checks against the upstream equipment record."""
import re
from ..validation import check_description
from .definition import STACK_DURATION, MAX_STACKS

PERCENT = re.compile(r'(\d+(?:\.\d+)?)%')


def validate_passive(entry, rank):
    values = entry['values']
    matches = [PERCENT.fullmatch(v) for v in values] if isinstance(values, list) and len(values) == 2 else None
    if not matches or not all(matches):
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, f'暴击伤害提升{values[0]}；生命之契的数值增加时，装备者造成的伤害提升{values[1]}。'
                             f'该效果持续{STACK_DURATION}秒，至多叠加{MAX_STACKS}次。')
    return [float(m[1]) for m in matches]
