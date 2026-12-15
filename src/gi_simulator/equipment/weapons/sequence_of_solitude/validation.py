"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description, percentages

# r1 描述：攻击命中敌人时，在目标位置基于生命值上限的40%，造成范围伤害。该效果每15秒至多触发一次。


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 1)
    check_description(
        entry,
        '攻击命中敌人时，在目标位置基于生命值上限的{values[0]}，造成范围伤害。该效果每15秒至多触发一次。'.format(
            values=values
        ),
    )
    return parsed
