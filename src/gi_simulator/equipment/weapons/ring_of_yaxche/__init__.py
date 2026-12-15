"""木棉之环（Ring of Yaxche）：在场施放元素战技后按当时生命值上限提升普通攻击伤害。"""
from .battle import battle_adapter
from .definition import EFFECT_NAME, IDENTITY, KEY, MECHANISMS, PASSIVE_NAME, SOURCE, passive_summary
from .mechanics import RingOfYaxche, expire_ring_of_yaxche
from .models import RingOfYaxcheState
from .validation import validate_passive

__all__ = [
    'EFFECT_NAME',
    'IDENTITY',
    'KEY',
    'MECHANISMS',
    'PASSIVE_NAME',
    'RingOfYaxche',
    'RingOfYaxcheState',
    'SOURCE',
    'battle_adapter',
    'expire_ring_of_yaxche',
    'passive_summary',
    'validate_passive',
]
