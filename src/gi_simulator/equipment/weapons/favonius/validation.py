"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description

def validate_passive(entry, rank):
    values = entry['values']
    if values != [f'{50 + rank * 10}%', str(13.5 - rank * 1.5).removesuffix('.0')]:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, f'攻击造成暴击时，有{values[0]}的几率产生少量元素微粒，能为角色恢复6点元素能量。该效果每{values[1]}秒只能触发一次。')
    return [float(value.rstrip('%')) for value in values]
