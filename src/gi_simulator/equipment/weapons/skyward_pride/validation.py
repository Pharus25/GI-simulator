"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description
from .definition import BUFF_DURATION, MAX_BLADES


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 2)
    check_description(
        entry,
        f'造成的伤害提高{values[0]}；施放元素爆发后：普通攻击和重击命中时会发出真空刃，'
        f'对路径上的敌人造成{values[1]}攻击力的伤害，持续{BUFF_DURATION}秒或直至发出{MAX_BLADES}次真空刃。',
    )
    return parsed
