"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description
from .definition import CONSUMMATION_NAME, CONSUMMATION_DURATION, STACK_INTERVAL, MAX_STACKS


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 2)
    check_description(entry, f'获得{values[0]}所有元素伤害加成；施放元素战技后，获得持续{CONSUMMATION_DURATION}秒的「{CONSUMMATION_NAME}」，'
                             f'攻击力每{STACK_INTERVAL}秒提升{values[1]}，该攻击力提升效果至多叠加{MAX_STACKS}次。'
                             f'当装备此武器的角色处于队伍后台时，「{CONSUMMATION_NAME}」的攻击力提升效果翻倍。')
    return parsed
