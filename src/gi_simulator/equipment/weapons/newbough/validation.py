"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：施放元素战技后的12秒内，装备者的攻击命中敌人时，会获得「蓊郁」：攻击力提升4%，元素精通提升20点。该效果持续6秒，至多叠加3层，每1秒至多触发一次。装备者处于队伍后台时，依然能触发上述效果。
# 辉映·星烁：「蓊郁」效果改为攻击力提升6%，且装备者造成的星烁反应伤害提升8%。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 4:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, "施放元素战技后的12秒内，装备者的攻击命中敌人时，会获得「蓊郁」：攻击力提升{values[0]}，元素精通提升{values[1]}点。该效果持续6秒，至多叠加3层，每1秒至多触发一次。装备者处于队伍后台时，依然能触发上述效果。\n辉映·星烁：「蓊郁」效果改为攻击力提升{values[2]}，且装备者造成的星烁反应伤害提升{values[3]}。".format(values=values))
    return [_number(value) for value in values]  # 百分比以百分点返回，例如 '60%' -> 60.0
