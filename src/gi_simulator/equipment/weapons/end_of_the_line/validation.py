"""Checks against the upstream endoftheline record (generated from r1～r5)."""
from ..validation import check_description, percentages


def validate_passive(entry, rank):
    values = percentages(entry['values'], 1)
    check_description(
        entry,
        f'施放元素战技后，将触发「沿洄」效果，在攻击命中敌人时造成{entry["values"][0]}攻击力的范围伤害，'
        '该效果将在15秒或触发3次范围伤害后移除。每2秒至多通过这种方式造成一次范围伤害，每12秒至多触发一次沿洄。',
    )
    return values
