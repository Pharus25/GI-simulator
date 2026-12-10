"""Checks against the upstream equipment record."""
from ..validation import check_description
from .definition import COOLDOWN


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 3 or not all(v.endswith('%') for v in values):
        raise ValueError('Weapon refinement parameters changed')
    attack, healing, damage = values
    check_description(entry, f'攻击力提高{attack}；受到伤害时触发：高扬抗争旗号的西风鹰之魂苏醒，恢复等同于攻击力的{healing}的生命值，'
                             f'并对周围的敌人造成{damage}攻击力的伤害。该效果每{COOLDOWN}秒只能触发一次。')
    return [float(v[:-1]) for v in values]
