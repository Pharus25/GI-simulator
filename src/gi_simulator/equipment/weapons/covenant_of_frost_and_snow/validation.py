"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：装备者施放元素战技后的12秒内，元素精通提升120点。


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        '装备者施放元素战技后的12秒内，元素精通提升{values[0]}点。'.format(values=values),
    )
    return [float(value) for value in values]
