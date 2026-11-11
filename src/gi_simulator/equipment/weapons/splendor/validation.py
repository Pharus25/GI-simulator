"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description

def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 2)
    check_description(entry, f'装备者的当前生命值提升或降低时，元素战技造成的伤害提升{values[0]}，该效果持续6秒，至多叠加3次，每0.2秒至多触发一次；队伍中其他角色的当前生命值提升或降低时，装备者的生命值上限提升{values[1]}，该效果持续6秒，至多叠加2次，每0.2秒至多触发一次。装备者处于队伍后台时，依然能触发上述效果。')
    return parsed
