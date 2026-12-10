"""Checks against the upstream equipment record."""
from ..validation import check_description
from .definition import BOOST_DURATION


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 3 or not all(v.endswith('%') for v in values):
        raise ValueError('Weapon refinement parameters changed')
    normal, skill, defense = values
    check_description(entry, f'普通攻击造成的伤害提升{normal}，元素战技造成的伤害提升{skill}；队伍中附近的角色在场上造成岩元素伤害后，'
                             f'上述效果进一步提升100%，持续{BOOST_DURATION}秒。此外，装备者的防御力提升{defense}。')
    return [float(v[:-1]) for v in values]
