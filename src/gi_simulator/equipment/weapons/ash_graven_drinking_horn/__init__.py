"""苍纹角杯（Ash-Graven Drinking Horn）：在场攻击命中触发基于生命值上限的物理范围伤害。"""
from .battle import battle_adapter
from .definition import IDENTITY, KEY, MECHANISMS, PASSIVE_NAME, SOURCE, passive_summary
from .mechanics import AshGravenDrinkingHorn, expire_ash_graven_drinking_horn, horn_proc_damage
from .models import AshGravenDrinkingHornState
from .validation import validate_passive

__all__ = [
    'AshGravenDrinkingHorn',
    'AshGravenDrinkingHornState',
    'IDENTITY',
    'KEY',
    'MECHANISMS',
    'PASSIVE_NAME',
    'SOURCE',
    'battle_adapter',
    'expire_ash_graven_drinking_horn',
    'horn_proc_damage',
    'passive_summary',
    'validate_passive',
]
