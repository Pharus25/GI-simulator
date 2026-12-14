"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：触发元素反应后的12秒内，生命值上限提高16%。月兆·满辉：该效果中的生命值上限额外提高16%。装备者处于队伍后台时，依然能触发上述效果。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, "触发元素反应后的12秒内，生命值上限提高{values[0]}。月兆·满辉：该效果中的生命值上限额外提高{values[1]}。装备者处于队伍后台时，依然能触发上述效果。".format(values=values))
    return [_number(value) for value in values]  # 百分比以百分点返回，例如 '60%' -> 60.0
