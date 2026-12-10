"""Checks against the upstream equipment record."""
import re
from ..validation import check_description
from .definition import STACK_DURATION, MAX_STACKS, STACK_INTERVAL

PERCENT = re.compile(r'(\d+(?:\.\d+)?)%')


def validate_passive(entry, rank):
    values = entry['values']
    matches = [PERCENT.fullmatch(v) for v in values] if isinstance(values, list) and len(values) == 5 else None
    if not matches or not all(matches):
        raise ValueError('Weapon refinement parameters changed')
    attack, normal, charged, stellar, speed = values
    check_description(entry, f'攻击力提升{attack}。当前生命值提升或降低时，普通攻击造成的伤害提升{normal}，重击造成的伤害提升{charged}，'
                             f'造成的星超导反应伤害提升{stellar}。该效果持续{STACK_DURATION}秒，至多叠加{MAX_STACKS}层，'
                             f'每{STACK_INTERVAL}秒至多触发一次；处于叠加{MAX_STACKS}层的状态下时，攻击速度提升{speed}。')
    return [float(m[1]) for m in matches]
