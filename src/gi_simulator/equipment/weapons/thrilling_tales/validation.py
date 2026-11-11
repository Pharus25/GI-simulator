"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description

def validate_passive(entry, rank):
    values = entry['values']
    if values != [f'{18 + rank * 6}%']:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, f'主动切换角色时，新登场的角色攻击力提升{values[0]}，持续10秒。该效果每20秒只能触发一次。')
    return [float(values[0].rstrip('%'))]
