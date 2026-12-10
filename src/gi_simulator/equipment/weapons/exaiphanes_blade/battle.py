"""攻击力提升与冷却的按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import WINDOW_KEY, COOLDOWN_KEY
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if key not in (WINDOW_KEY, COOLDOWN_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
