"""Checks against the upstream equipment record."""
import re
from ..validation import check_description

PERCENT = r'(\d+(?:\.\d+)?)%'


def validate_passive(entry, rank):
    values = entry['values']
    pairs = [re.fullmatch(f'{PERCENT}/{PERCENT}', v) for v in values[1:]] if isinstance(values, list) and len(values) == 3 else []
    single = re.fullmatch(PERCENT, values[0]) if pairs else None
    if single is None or not all(pairs):
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, f'触发扩散或星扩散反应后的12秒内，攻击力提高{values[0]}。此外，队伍中存在至少1/2名与装备者元素类型不同的角色时，'
                             f'装备者重击造成的伤害提高{values[1]}，元素爆发造成的伤害提高{values[2]}。')
    return [float(single[1]), float(pairs[0][1]), float(pairs[0][2]), float(pairs[1][1]), float(pairs[1][2])]
