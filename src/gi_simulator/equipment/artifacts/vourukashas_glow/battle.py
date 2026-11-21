"""受伤层数的按帧到期（每层独立）。"""
from gi_simulator.battle.hooks import BattleAdapter
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if not key.startswith('vourukashasglow.stack'):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
