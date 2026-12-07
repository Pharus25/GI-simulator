"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description
from .definition import BUFF_DURATION, COOLDOWN


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 2)
    check_description(
        entry,
        f'攻击力提高{values[0]}；攻击命中生命值低于30%的敌人时，队伍中所有成员的攻击力提高{values[1]}，'
        f'持续{BUFF_DURATION}秒。该效果{COOLDOWN}秒只能触发一次。',
    )
    return parsed
