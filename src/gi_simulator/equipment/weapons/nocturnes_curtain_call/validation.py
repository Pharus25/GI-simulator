"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：生命值上限提高10%。装备者触发月曜反应或对敌人造成月曜反应伤害时，将为装备者恢复14点元素能量，并获得持续12秒的「丰饶海的神酒」效果：生命值上限进一步提高14%，月曜反应伤害的暴击伤害提升60%。恢复元素能量效果每18秒至多触发一次，装备者处于队伍后台时，依然能触发上述效果。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 4:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, "生命值上限提高{values[0]}。装备者触发月曜反应或对敌人造成月曜反应伤害时，将为装备者恢复{values[1]}点元素能量，并获得持续12秒的「丰饶海的神酒」效果：生命值上限进一步提高{values[2]}，月曜反应伤害的暴击伤害提升{values[3]}。恢复元素能量效果每18秒至多触发一次，装备者处于队伍后台时，依然能触发上述效果。".format(values=values))
    return [_number(value) for value in values]  # 百分比为百分点，能量为点数
