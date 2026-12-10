"""冬极白星：四类白夜极星的独立十二秒到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import STACK_KEYS
from .mechanics import expire_in_place

_WINDOW_KEYS = tuple(STACK_KEYS.values())


def expire_state(ctx, window_key, target):
    if window_key not in _WINDOW_KEYS:
        return False
    expire_in_place(ctx.equipment_state(), window_key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
