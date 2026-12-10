"""悬木祝赐（每层独立）与两种获取限频的按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .mechanics import PREFIX, expire_in_place


def expire_state(ctx, key, target):
    if not key.startswith(PREFIX):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
