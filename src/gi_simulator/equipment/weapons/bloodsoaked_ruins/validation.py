"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：施放元素爆发后的3.5秒内，装备者对敌人造成的月感电反应伤害提高36%。此外，装备者触发月感电反应后，将获得「荒落的挽歌」：暴击伤害提高28%，持续6秒；并为装备者恢复12点元素能量，每14秒至多通过这种方式恢复一次元素能量。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 3:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, "施放元素爆发后的3.5秒内，装备者对敌人造成的月感电反应伤害提高{values[0]}。此外，装备者触发月感电反应后，将获得「荒落的挽歌」：暴击伤害提高{values[1]}，持续6秒；并为装备者恢复{values[2]}点元素能量，每14秒至多通过这种方式恢复一次元素能量。".format(values=values))
    return [_number(value) for value in values]  # 月感电增伤、暴伤为百分点，能量为点数
