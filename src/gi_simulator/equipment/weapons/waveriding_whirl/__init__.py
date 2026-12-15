"""乘浪的回旋（Waveriding Whirl）：在场施放元素战技后按队内水元素角色数提升生命值上限。"""
from .battle import battle_adapter
from .definition import IDENTITY, KEY, MECHANISMS, PASSIVE_NAME, SOURCE, passive_summary
from .mechanics import WaveridingWhirl, expire_waveriding_whirl
from .models import WaveridingWhirlState
from .validation import validate_passive

__all__ = [
    'IDENTITY',
    'KEY',
    'MECHANISMS',
    'PASSIVE_NAME',
    'SOURCE',
    'WaveridingWhirl',
    'WaveridingWhirlState',
    'battle_adapter',
    'expire_waveriding_whirl',
    'passive_summary',
    'validate_passive',
]
