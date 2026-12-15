"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：队伍中的角色触发火元素相关反应后，装备者元素战技造成的伤害提升16%，持续8秒。该效果队伍中的角色处于队伍后台时也能触发。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, "队伍中的角色触发火元素相关反应后，装备者元素战技造成的伤害提升{values[0]}，持续8秒。该效果队伍中的角色处于队伍后台时也能触发。".format(values=values))
    return [_number(value) for value in values]  # 百分比以百分点返回，例如 '60%' -> 60.0
