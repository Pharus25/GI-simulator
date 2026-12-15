"""无垠蔚蓝之歌（Ballad of the Boundless Blue）：在场普攻/重击命中叠层提升普攻与重击伤害。"""
from .battle import battle_adapter
from .definition import IDENTITY, KEY, MECHANISMS, PASSIVE_NAME, SOURCE, passive_summary
from .mechanics import BalladOfTheBoundlessBlue, expire_ballad_of_the_boundless_blue
from .models import BalladOfTheBoundlessBlueState
from .validation import validate_passive

__all__ = [
    'BalladOfTheBoundlessBlue',
    'BalladOfTheBoundlessBlueState',
    'IDENTITY',
    'KEY',
    'MECHANISMS',
    'PASSIVE_NAME',
    'SOURCE',
    'battle_adapter',
    'expire_ballad_of_the_boundless_blue',
    'passive_summary',
    'validate_passive',
]
