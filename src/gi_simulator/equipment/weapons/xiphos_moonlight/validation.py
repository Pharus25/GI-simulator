"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：每10秒，产生如下效果：装备者的每点元素精通，都会为该角色提升0.036%元素充能效率，并基于该提升的30%为队伍中附近的其他角色提升元素充能效率，持续12秒，多件同名武器产生的此效果可以叠加。角色处于队伍后台时也能触发效果。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        "每10秒，产生如下效果：装备者的每点元素精通，都会为该角色提升{values[0]}元素充能效率，"
        "并基于该提升的30%为队伍中附近的其他角色提升元素充能效率，持续12秒，多件同名武器产生的此效果可以叠加。"
        "角色处于队伍后台时也能触发效果。".format(values=values),
    )
    return [_number(value) for value in values]
