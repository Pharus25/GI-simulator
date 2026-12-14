"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：受到伤害时，生成一个伤害吸收量等同于生命值上限20%的护盾，持续10秒或直到护盾失效,每45秒只能触发一次。角色处于护盾庇护下时，造成的伤害提升12%。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 3:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, "受到伤害时，生成一个伤害吸收量等同于生命值上限{values[0]}的护盾，持续10秒或直到护盾失效,每{values[1]}秒只能触发一次。角色处于护盾庇护下时，造成的伤害提升{values[2]}。".format(values=values))
    return [_number(value) for value in values]  # 百分比以百分点返回，例如 '60%' -> 60.0
