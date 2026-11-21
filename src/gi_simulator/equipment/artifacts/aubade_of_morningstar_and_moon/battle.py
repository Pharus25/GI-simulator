"""登场 3 秒宽限的按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .mechanics import GRACE_KEY, expire_in_place


def expire_state(ctx, key, target):
    if key != GRACE_KEY:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
