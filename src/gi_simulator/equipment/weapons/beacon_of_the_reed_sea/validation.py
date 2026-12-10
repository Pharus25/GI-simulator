"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description
from .definition import BUFF_DURATION


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 3)
    check_description(
        entry,
        f'元素战技命中敌人后，攻击力提升{values[0]}，持续{BUFF_DURATION}秒；'
        f'受到伤害后，攻击力提升{values[1]}，持续{BUFF_DURATION}秒。上述2种效果角色处于队伍后台时也能触发。'
        f'此外，不处于护盾庇护下时，生命值上限提高{values[2]}。',
    )
    return parsed
