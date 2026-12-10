"""Checks against the upstream equipment record (generated from r1～r5)."""
import re
from ..validation import check_description


def validate_passive(entry, rank):
    values = entry['values']
    match = re.fullmatch(r'(\d+(?:\.\d+)?)%', values[0]) if isinstance(values, list) and len(values) == 2 else None
    tiers = re.fullmatch(r'(\d+(?:\.\d+)?)/(\d+(?:\.\d+)?)/(\d+(?:\.\d+)?)/(\d+(?:\.\d+)?)%', values[1]) if match else None
    if tiers is None:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        f'元素战技和元素爆发造成的伤害提高{values[0]}；普通攻击、重击、元素战技或元素爆发命中敌人后，'
        f'将产生1层持续12秒的「白夜极星」效果。处于1/2/3/4层「白夜极星」效果下时，攻击力将提高{values[1]}。'
        f'由普通攻击、重击、元素战技或元素爆发产生的「白夜极星」将分别独立存在。',
    )
    return [float(match[1]), *(float(t) for t in tiers.groups())]
