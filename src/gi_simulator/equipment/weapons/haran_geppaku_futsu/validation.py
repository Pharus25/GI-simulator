"""Checks against the upstream equipment record."""
from ..validation import check_description
from .definition import WAVESPIKE_NAME, RIPPING_NAME, MAX_WAVESPIKE, WAVESPIKE_INTERVAL, RIPPING_DURATION


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2 or not all(v.endswith('%') for v in values):
        raise ValueError('Weapon refinement parameters changed')
    elemental, normal = values
    check_description(entry, f'获得{elemental}所有元素伤害加成；队伍中附近的其他角色在施放元素战技时，会为装备该武器的角色产生1层'
                             f'「{WAVESPIKE_NAME}」效果，至多叠加{MAX_WAVESPIKE}层，每{WAVESPIKE_INTERVAL}秒最多触发1次。'
                             f'装备该武器的角色施放元素战技时，如果有积累的「{WAVESPIKE_NAME}」效果，则将消耗已有的'
                             f'「{WAVESPIKE_NAME}」，获得「{RIPPING_NAME}」：根据消耗的层数，每层提升{normal}普通攻击伤害，'
                             f'持续{RIPPING_DURATION}秒。')
    return [float(v[:-1]) for v in values]
