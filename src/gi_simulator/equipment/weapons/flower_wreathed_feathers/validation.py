"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description, percentages

# r1 描述：滑翔消耗的体力降低15%。进行瞄准射击时，每0.5秒提升重击造成的伤害6%，该效果最多叠加6层，并将在不处于瞄准状态下10秒后移除。


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 1)
    check_description(
        entry,
        '滑翔消耗的体力降低15%。进行瞄准射击时，每0.5秒提升重击造成的伤害{values[0]}，该效果最多叠加6层，并将在不处于瞄准状态下10秒后移除。'.format(
            values=values
        ),
    )
    return parsed
