"""Checks against the upstream equipment record (generated from r1～r5)."""
import re
from ..validation import check_description


def _pct(value):
    if not isinstance(value, str) or not re.fullmatch(r'\d+(?:\.\d+)?%', value):
        raise ValueError(f'Expected percentage, got {value!r}')
    return float(value[:-1])


def _pct_tiers(value):
    parts = value.split('/') if isinstance(value, str) else []
    if len(parts) != 3:
        raise ValueError(f'Expected 3 slash-separated percentages, got {value!r}')
    return [_pct(part) for part in parts]


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        '装备者能获得「疗护」效果，持有1/2/3层疗护时，生命值上限提升{values[0]}。'
        '在下列情况下，装备者将各获得1层疗护：施放元素战技时，持续25秒；'
        '生命之契的数值增加时，持续25秒；进行治疗时，持续20秒，装备者处于队伍后台时依然能触发。'
        '每层疗护的持续时间独立计算。此外，处于3层疗护状态下时，元素爆发的暴击率提升{values[1]}，'
        '该效果将在疗护不足3层4秒后移除。'.format(values=values),
    )
    return [*_pct_tiers(values[0]), _pct(values[1])]
