"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：元素能量减少后，装备者的元素精通提升40点。该效果持续18秒，至多叠加2层。


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        '元素能量减少后，装备者的元素精通提升{values[0]}点。该效果持续18秒，至多叠加2层。'.format(values=values),
    )
    return [float(value) for value in values]
