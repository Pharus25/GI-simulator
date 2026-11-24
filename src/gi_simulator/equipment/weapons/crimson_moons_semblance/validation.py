"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description
from .definition import BOND, INTERVAL, THRESHOLD


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 2)
    check_description(entry, f'重击命中敌人时，赋予生命值上限{BOND}%的生命之契，该效果每{INTERVAL}秒至多触发一次。'
                             f'此外，装备者具有生命之契时，造成的伤害提升{values[0]}；若生命之契的数值大于等于生命值上限的'
                             f'{THRESHOLD}%，造成的伤害将进一步提升{values[1]}。')
    return parsed
