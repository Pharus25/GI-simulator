"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description

def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 3)
    check_description(entry, f'施放元素战技后的12秒内，攻击力提升{values[0]}。持续期间，装备者的元素能量为0时，攻击力还会提升{values[1]}，且暴击伤害提升{values[2]}。')
    return parsed
