"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 2)
    check_description(entry, f'生命值提升{values[0]}。周围存在敌人时，装备该武器的角色造成的伤害都会提升{values[1]}，'
                             '不论该角色处于场上或是处于队伍后台。')
    return parsed
