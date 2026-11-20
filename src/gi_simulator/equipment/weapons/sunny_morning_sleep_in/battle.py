"""三项元素精通提升的按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import WINDOWS
from .mechanics import expire_in_place

KEYS = {key for key, _ in WINDOWS.values()}


def expire_state(ctx, key, target):
    if key not in KEYS:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
