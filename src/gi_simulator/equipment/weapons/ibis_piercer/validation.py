"""Checks against the upstream ibispiercer record (generated from r1～r5)."""
import re
from ..validation import check_description

_EM = re.compile(r'\d+(?:\.\d+)?')


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1 or not isinstance(values[0], str) or not _EM.fullmatch(values[0]):
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        f'重击命中敌人后的6秒内，角色元素精通提升{values[0]}点。该效果至多叠加2层，每0.5秒至多触发一次。',
    )
    return [float(values[0])]
