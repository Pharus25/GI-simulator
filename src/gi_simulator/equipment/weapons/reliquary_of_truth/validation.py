"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：暴击率提升8%。施放元素战技时，装备者获得「伪言之秘」效果：元素精通提升80点，持续12秒。装备者对敌人造成月绽放反应伤害时，装备者获得「真识之月」效果：暴击伤害提升24%，持续4秒。「伪言之秘」效果与「真识之月」效果同时存在时，这些效果分别提升50%。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 3:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, "暴击率提升{values[0]}。施放元素战技时，装备者获得「伪言之秘」效果：元素精通提升{values[1]}点，持续12秒。装备者对敌人造成月绽放反应伤害时，装备者获得「真识之月」效果：暴击伤害提升{values[2]}，持续4秒。「伪言之秘」效果与「真识之月」效果同时存在时，这些效果分别提升50%。".format(values=values))
    return [_number(value) for value in values]  # 百分比以百分点返回，例如 '60%' -> 60.0
