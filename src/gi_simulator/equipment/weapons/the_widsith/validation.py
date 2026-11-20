"""Checks against the upstream equipment record."""
import re
from ..validation import check_description
from .definition import THEME_DURATION, COOLDOWN


def validate_passive(entry, rank):
    values = entry['values']
    if (not isinstance(values, list) or len(values) != 3 or not all(re.fullmatch(r'\d+(?:\.\d+)?%', v) for v in values[:2])
            or not re.fullmatch(r'\d+(?:\.\d+)?', values[2])):
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, f'角色登场时，随机获得一个主题曲，持续{THEME_DURATION}秒。每{COOLDOWN}秒只能触发一次。'
                             f'宣叙调：攻击力提升{values[0]}；咏叹调：全元素伤害提升{values[1]};间奏曲：元素精通提升{values[2]}。')
    return [float(values[0][:-1]), float(values[1][:-1]), float(values[2])]
