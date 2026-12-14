"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：施放元素战技时，攻击力提升12%，持续15秒，并赋予生命值上限25%的生命之契，该效果每10秒至多触发一次。生命之契清除时，基于清除值的2.4%提升至多150点攻击力，持续15秒。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 3:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        "施放元素战技时，攻击力提升{values[0]}，持续15秒，并赋予生命值上限25%的生命之契，该效果每10秒至多触发一次。"
        "生命之契清除时，基于清除值的{values[1]}提升至多{values[2]}点攻击力，持续15秒。".format(values=values),
    )
    return [_number(value) for value in values]
