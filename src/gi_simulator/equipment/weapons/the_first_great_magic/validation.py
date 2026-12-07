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
    if not isinstance(values, list) or len(values) != 3:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        '重击造成的伤害提升{values[0]}；队伍中每存在一位与装备者元素类型相同的角色（包括装备者自身），'
        '将获得1层「手法」效果；每存在一位元素类型不同的角色，将获得1层「演技」效果。'
        '处于1/2/3层及以上「手法」效果下时，攻击力提升{values[1]}；'
        '处于1/2/3层及以上「演技」效果下时，移动速度提升{values[2]}。'.format(values=values),
    )
    return [_pct(values[0]), *_pct_tiers(values[1]), *_pct_tiers(values[2])]
