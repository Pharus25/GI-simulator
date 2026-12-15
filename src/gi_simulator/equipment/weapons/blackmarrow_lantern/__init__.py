"""乌髓孑灯（Blackmarrow Lantern）：常驻提升装备者的绽放与直接月绽放反应伤害，月兆·满辉额外提升。"""
from .definition import IDENTITY, KEY, MECHANISMS, PASSIVE_NAME, SOURCE, passive_summary
from .mechanics import BlackmarrowLantern
from .validation import validate_passive

__all__ = [
    'BlackmarrowLantern',
    'IDENTITY',
    'KEY',
    'MECHANISMS',
    'PASSIVE_NAME',
    'SOURCE',
    'passive_summary',
    'validate_passive',
]
