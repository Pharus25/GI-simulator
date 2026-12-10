"""攻击力窗口与流电圣敕的按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .mechanics import WINDOW_KEY, EDICT_KEY, expire_in_place


def expire_state(ctx, key, target):
    if key not in (WINDOW_KEY, EDICT_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
