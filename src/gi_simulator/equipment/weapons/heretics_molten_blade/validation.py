"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description
from .definition import BUFF_DURATION, BUFF_NAME, COOLDOWN

# r1 描述：装备者施放元素战技后，获得「映落瞳中的初光」：持续期间，将记录装备者的移动距离，每秒都将基于上一秒记录的移动距离，使装备者获得最低18%、最高36%的攻击力加成。该效果持续14秒，每14秒至多触发一次，并会在装备者退场时移除。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        f'装备者施放元素战技后，获得「{BUFF_NAME}」：持续期间，将记录装备者的移动距离，'
        f'每秒都将基于上一秒记录的移动距离，使装备者获得最低{values[0]}、最高{values[1]}的攻击力加成。'
        f'该效果持续{BUFF_DURATION}秒，每{COOLDOWN}秒至多触发一次，并会在装备者退场时移除。',
    )
    return [_number(value) for value in values]
