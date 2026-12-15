"""Checks against the upstream kingssquire record (generated from r1～r5)."""
import re
from ..validation import check_description

_EM = re.compile(r'\d+(?:\.\d+)?')
_PERCENT = re.compile(r'\d+(?:\.\d+)?%')


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError('Weapon refinement parameters changed')
    em_raw, dmg_raw = values
    if not isinstance(em_raw, str) or not _EM.fullmatch(em_raw):
        raise ValueError(f'Expected elemental mastery integer/number, got {em_raw!r}')
    if not isinstance(dmg_raw, str) or not _PERCENT.fullmatch(dmg_raw):
        raise ValueError(f'Expected percentage, got {dmg_raw!r}')
    check_description(
        entry,
        f'施放元素战技或元素爆发时，将获得「森林教诲」的效果，元素精通提升{em_raw}点，持续12秒。'
        f'该效果将在切换角色时移除。森林教诲的持续时间结束或被移除时，将对附近一名敌人造成{dmg_raw}攻击力的伤害。'
        '森林教诲每20秒至多触发一次。',
    )
    return [float(em_raw), float(dmg_raw[:-1])]
