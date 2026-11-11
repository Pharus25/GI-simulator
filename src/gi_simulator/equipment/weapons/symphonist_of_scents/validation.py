"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description

def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 3)
    expected = (f'攻击力提升{values[0]}；当装备此武器的角色处于队伍后台时，攻击力额外提升{values[1]}。'
                f'进行治疗后，装备者与受到治疗的角色会获得「甘美回奏」的效果，攻击力提升{values[2]}，持续3秒。装备者处于队伍后台时，依然能触发上述效果。')
    check_description(entry, expected)
    return parsed
