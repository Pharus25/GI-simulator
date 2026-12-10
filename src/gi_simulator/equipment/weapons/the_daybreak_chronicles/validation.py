"""Checks against the upstream equipment record (generated from r1～r5)."""
import re
from ..validation import check_description


def _pct(value):
    if not isinstance(value, str) or not re.fullmatch(r'\d+(?:\.\d+)?%', value):
        raise ValueError(f'Expected percentage, got {value!r}')
    return float(value[:-1])


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 5:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        '装备者获得「渐起的晓风」：脱离战斗状态3秒后，普通攻击、元素战技和元素爆发造成的伤害提升{values[0]}。'
        '在战斗状态下，上述伤害提升效果每秒降低{values[1]}，直到降低至0%；'
        '装备者的普通攻击、元素战技或元素爆发命中敌人时，对应类别的伤害提升效果提升{values[2]}，'
        '直到提升至{values[3]}，上述每种类别的攻击每0.1秒至多触发一次该效果。装备者处于队伍后台时，依然能触发上述效果。\n'
        '此外，队伍拥有「魔导·秘仪」效果时，装备者的普通攻击、元素战技或元素爆发命中敌人时，'
        '改为使所有类别的伤害提升效果提升{values[4]}。'.format(values=values),
    )
    return [_pct(value) for value in values]
