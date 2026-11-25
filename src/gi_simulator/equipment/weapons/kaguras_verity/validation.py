"""Checks against the upstream equipment record."""
import re
from ..validation import check_description
from .definition import DANCE_NAME, STACK_DURATION, MAX_STACKS

PERCENT = re.compile(r'(\d+(?:\.\d+)?)%')


def validate_passive(entry, rank):
    values = entry['values']
    matches = [PERCENT.fullmatch(v) for v in values] if isinstance(values, list) and len(values) == 3 else None
    if not matches or not all(matches):
        raise ValueError('Weapon refinement parameters changed')
    skill, stellar, elemental = values
    check_description(entry, f'施放元素战技时，将获得「{DANCE_NAME}」的效果，使装备该武器的角色的元素战技造成的伤害提高{skill}，'
                             f'造成的星超导反应伤害提升{stellar}，该效果持续{STACK_DURATION}秒，至多叠加{MAX_STACKS}层。'
                             f'持有{MAX_STACKS}层时，该角色获得{elemental}所有元素伤害加成。')
    return [float(m[1]) for m in matches]
