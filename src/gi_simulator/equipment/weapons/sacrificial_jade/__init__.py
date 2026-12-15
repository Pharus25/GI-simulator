"""遗祀玉珑（Sacrificial Jade）：后台 5 秒获得生命与精通增益，前台 10 秒失去。"""
from .battle import battle_adapter
from .definition import IDENTITY, KEY, MECHANISMS, PASSIVE_NAME, SOURCE, passive_summary
from .mechanics import SacrificialJade, expire_sacrificial_jade, grant_sacrificial_jade
from .models import SacrificialJadeState
from .validation import validate_passive

__all__ = [
    'IDENTITY',
    'KEY',
    'MECHANISMS',
    'PASSIVE_NAME',
    'SOURCE',
    'SacrificialJade',
    'SacrificialJadeState',
    'battle_adapter',
    'expire_sacrificial_jade',
    'grant_sacrificial_jade',
    'passive_summary',
    'validate_passive',
]
