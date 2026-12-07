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
        '防御力提高{values[0]}。装备者的元素战技或月结晶攻击命中敌人时，将获得持续6秒的「霜妖精的报恩」效果：'
        '装备者造成的岩元素伤害提升{values[1]}，月结晶反应伤害提升{values[2]}；'
        '持续期间，若装备者附近存在月笼，则队伍中附近的所有其他角色还会获得「霜妖精的恶戏」效果：'
        '造成的岩元素伤害提升{values[3]}，月结晶反应伤害提升{values[4]}。装备者处于队伍后台时，依然能触发上述效果。'.format(values=values),
    )
    return [_pct(value) for value in values]
