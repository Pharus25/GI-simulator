"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description
from .definition import TRANSCENDENCE_NAME, STACK_DURATION, MAX_STACKS, STACK_INTERVAL


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 2)
    check_description(entry, f'攻击力提升{values[0]}。\n此外，装备者的重击每次命中敌人后，都会短暂达成「{TRANSCENDENCE_NAME}」：'
                             f'使装备者的星超导和星扩散反应伤害提升{values[1]}，持续{STACK_DURATION}秒。该效果至多叠加{MAX_STACKS}层，'
                             f'每{STACK_INTERVAL:g}秒至多叠加一层。')
    return parsed
