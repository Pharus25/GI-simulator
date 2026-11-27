"""约印、移除窗口与月结晶限频的按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .mechanics import SEAL_KEY, CLEAR_KEY, LUNAR_KEY, expire_in_place


def expire_state(ctx, key, target):
    if key not in (SEAL_KEY, CLEAR_KEY, LUNAR_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
