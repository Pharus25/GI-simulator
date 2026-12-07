"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：施放元素爆发或创造护盾后的3秒内，将产生「定土玉圭」效果：每2.5秒恢复4.5点元素能量，并基于装备者的生命值上限，每1000点使其对应元素类型的元素伤害加成提高0.3%，至多提高12%。装备该武器的角色处于队伍后台时，依然能产生「定土玉圭」效果。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 3:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, "施放元素爆发或创造护盾后的3秒内，将产生「定土玉圭」效果：每2.5秒恢复{values[0]}点元素能量，并基于装备者的生命值上限，每1000点使其对应元素类型的元素伤害加成提高{values[1]}，至多提高{values[2]}。装备该武器的角色处于队伍后台时，依然能产生「定土玉圭」效果。".format(values=values))
    return [_number(value) for value in values]  # 百分比以百分点返回，例如 '60%' -> 60.0
