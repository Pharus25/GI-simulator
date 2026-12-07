"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description
from .definition import ATTACK_SPEED_PERCENT, MAX_STACKS, STACK_DURATION, TRIGGER_INTERVAL


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 2)
    check_description(
        entry,
        f'攻击速度提升{ATTACK_SPEED_PERCENT}%。普通攻击命中敌人/施放元素战技/开始重击时，'
        f'装备者将分别获得1/2/2层「四风诗系」：造成的伤害提升{values[0]}，该效果持续{STACK_DURATION}秒，'
        f'至多叠加{MAX_STACKS}次，每{TRIGGER_INTERVAL}秒至多触发一次。\n'
        f'此外，队伍拥有「魔导·秘仪」效果时，每层「四风诗系」还会使装备者的暴击伤害提高{values[1]}。',
    )
    return parsed
