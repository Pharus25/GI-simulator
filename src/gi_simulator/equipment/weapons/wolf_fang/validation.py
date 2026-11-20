"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description
from .definition import STACK_DURATION, MAX_STACKS, STACK_INTERVAL


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 3)
    check_description(entry, f'元素战技与元素爆发造成的伤害提升{values[0]}。元素战技命中敌人时，元素战技的暴击率提升{values[1]}；'
                             f'元素爆发命中敌人时，元素爆发的暴击率提升{values[2]}。上述两种效果各自持续{STACK_DURATION}秒，'
                             f'至多叠加{MAX_STACKS}次，每{STACK_INTERVAL:g}秒至多触发一次。')
    return parsed
