"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：施放元素战技时，获得风之花的悠古愿望加持，攻击力提升16%，持续6秒。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        '施放元素战技时，获得风之花的悠古愿望加持，攻击力提升{values[0]}，持续6秒。'.format(values=values),
    )
    return [_number(value) for value in values]
