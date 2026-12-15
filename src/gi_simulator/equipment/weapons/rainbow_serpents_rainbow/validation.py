"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description, percentages

# r1 描述：装备者处于队伍后台时，装备者的攻击命中敌人后的8秒内，攻击力提升28%。


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 1)
    check_description(
        entry,
        '装备者处于队伍后台时，装备者的攻击命中敌人后的8秒内，攻击力提升{values[0]}。'.format(
            values=values
        ),
    )
    return parsed
