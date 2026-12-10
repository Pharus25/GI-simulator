"""叠层与叠层间隔的按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import KEYS
from .mechanics import expire_in_place

ALL_KEYS = {k for pair in KEYS.values() for k in pair}


def expire_state(ctx, key, target):
    if key not in ALL_KEYS:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
