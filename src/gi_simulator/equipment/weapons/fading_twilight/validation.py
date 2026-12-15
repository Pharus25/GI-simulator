"""Checks against the upstream fadingtwilight record (generated from r1～r5)."""
import re
from ..validation import check_description

# r1 描述：具有夕暮、流霞、朝晖三种状态，分别能使造成的伤害提升6%/10%/14%。攻击命中敌人后，将转换为下一种状态，每7秒至多转换一次状态。装备该武器的角色处于队伍后台时该效果依旧能触发转换。

_PERCENT = re.compile(r'\d+(?:\.\d+)?%')


def _pct(value):
    if not isinstance(value, str) or not _PERCENT.fullmatch(value):
        raise ValueError(f'Expected percentage, got {value!r}')
    return float(value[:-1])


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1 or not isinstance(values[0], str):
        raise ValueError('Weapon refinement parameters changed')
    parts = values[0].split('/')
    if len(parts) != 3:
        raise ValueError(f'Expected 3 slash-separated percentages, got {values[0]!r}')
    check_description(
        entry,
        f'具有夕暮、流霞、朝晖三种状态，分别能使造成的伤害提升{values[0]}。'
        '攻击命中敌人后，将转换为下一种状态，每7秒至多转换一次状态。'
        '装备该武器的角色处于队伍后台时该效果依旧能触发转换。',
    )
    return [_pct(part) for part in parts]
