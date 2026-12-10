"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：元素战技造成水元素或草元素伤害时，装备者获得「终北圣言」效果：元素精通提升60点，持续4.5秒；队伍中附近的角色触发月绽放反应时，装备者获得「朔月诗篇」效果：元素精通提升60点，持续10秒；「终北圣言」效果与「朔月诗篇」效果同时存在时，队伍中附近的所有角色触发的绽放反应造成的伤害提升120%，超绽放、烈绽放反应造成的伤害提升80%，月绽放反应伤害提升40%，该效果无法叠加。装备者处于队伍后台时，依然能触发上述效果。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 5:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, "元素战技造成水元素或草元素伤害时，装备者获得「终北圣言」效果：元素精通提升{values[0]}点，持续4.5秒；队伍中附近的角色触发月绽放反应时，装备者获得「朔月诗篇」效果：元素精通提升{values[1]}点，持续10秒；「终北圣言」效果与「朔月诗篇」效果同时存在时，队伍中附近的所有角色触发的绽放反应造成的伤害提升{values[2]}，超绽放、烈绽放反应造成的伤害提升{values[3]}，月绽放反应伤害提升{values[4]}，该效果无法叠加。装备者处于队伍后台时，依然能触发上述效果。".format(values=values))
    return [_number(value) for value in values]  # 精通为点数，反应增伤为百分点
