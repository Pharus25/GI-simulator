"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：普通攻击或下落攻击命中敌人后，将获得「荣花之歌」：防御力提高8%，并获得10%所有元素伤害加成，该效果持续6秒，至多叠加2层，每0.1秒至多触发一次。该效果叠加至2层或2层的持续时间刷新时，基于装备者的防御力，每1000点使队伍中附近所有角色的所有元素伤害加成提高8%，至多提高25.6%，持续15秒。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 4:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, "普通攻击或下落攻击命中敌人后，将获得「荣花之歌」：防御力提高{values[0]}，并获得{values[1]}所有元素伤害加成，该效果持续6秒，至多叠加2层，每0.1秒至多触发一次。该效果叠加至2层或2层的持续时间刷新时，基于装备者的防御力，每1000点使队伍中附近所有角色的所有元素伤害加成提高{values[2]}，至多提高{values[3]}，持续15秒。".format(values=values))
    return [_number(value) for value in values]  # 百分比以百分点返回，例如 '60%' -> 60.0
