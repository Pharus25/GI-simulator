"""Checks against the upstream equipment record (generated from r1～r5)."""
import re
from ..validation import check_description
from .definition import ENERGY_TIER_HIGH, ENERGY_TIER_LOW

# r1 描述：元素爆发造成的伤害提高20%；装备者的元素能量上限不超过60/40点时，元素爆发造成的伤害额外提高16%/28%。

_PERCENT = re.compile(r'\d+(?:\.\d+)?%')


def _pct(value):
    if not isinstance(value, str) or not _PERCENT.fullmatch(value):
        raise ValueError(f'Expected percentage, got {value!r}')
    return float(value[:-1])


def _pct_tiers(value):
    parts = value.split('/') if isinstance(value, str) else []
    if len(parts) != 2:
        raise ValueError(f'Expected 2 slash-separated percentages, got {value!r}')
    return [_pct(part) for part in parts]


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        f'元素爆发造成的伤害提高{values[0]}；装备者的元素能量上限不超过'
        f'{ENERGY_TIER_HIGH}/{ENERGY_TIER_LOW}点时，元素爆发造成的伤害额外提高{values[1]}。',
    )
    return [_pct(values[0]), *_pct_tiers(values[1])]
