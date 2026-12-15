"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：装备者获得「银染的血契」：队伍中每存在一位冰元素类型的角色，装备者的元素精通提升24点；队伍中每存在一位雷元素类型的角色，装备者的攻击力提升4.8%。至多4位冰元素类型或雷元素类型的角色可以提供上述效果。
# 辉映·星烁：「银染的血契」效果改为：队伍中每存在一位冰元素类型或雷元素类型的角色，装备者的元素精通提升20点，造成的星烁反应伤害提升6%。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 4:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, "装备者获得「银染的血契」：队伍中每存在一位冰元素类型的角色，装备者的元素精通提升{values[0]}点；队伍中每存在一位雷元素类型的角色，装备者的攻击力提升{values[1]}。至多4位冰元素类型或雷元素类型的角色可以提供上述效果。\n辉映·星烁：「银染的血契」效果改为：队伍中每存在一位冰元素类型或雷元素类型的角色，装备者的元素精通提升{values[2]}点，造成的星烁反应伤害提升{values[3]}。".format(values=values))
    return [_number(value) for value in values]  # 百分比以百分点返回，例如 '60%' -> 60.0
