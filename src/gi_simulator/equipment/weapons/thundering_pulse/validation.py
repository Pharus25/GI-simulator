"""Checks against the upstream equipment record."""
import re
from ..validation import check_description
from .definition import EMBLEM_NAME, NORMAL_DURATION, SKILL_DURATION


def validate_passive(entry, rank):
    values = entry['values']
    match = re.fullmatch(r'(\d+(?:\.\d+)?)%', values[0]) if isinstance(values, list) and len(values) == 2 else None
    tiers = re.fullmatch(r'(\d+(?:\.\d+)?)/(\d+(?:\.\d+)?)/(\d+(?:\.\d+)?)%', values[1]) if match else None
    if tiers is None:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, f'攻击力提高{values[0]}，并能获得「{EMBLEM_NAME}」的威势。{EMBLEM_NAME}：持有1/2/3层{EMBLEM_NAME}时，'
                             f'普通攻击造成的伤害提高{values[1]}。在下列情况下，角色将各获得1层{EMBLEM_NAME}：普通攻击造成伤害时，'
                             f'持续{NORMAL_DURATION}秒；施放元素战技时，持续{SKILL_DURATION}秒；此外，角色元素能量低于100%时，'
                             f'将获得1层{EMBLEM_NAME}，此{EMBLEM_NAME}会在角色的元素能量充满时消失。每层{EMBLEM_NAME}的持续时间独立计算。')
    return [float(match[1]), *(float(t) for t in tiers.groups())]
