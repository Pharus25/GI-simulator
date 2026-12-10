"""狼的末路：三十秒触发冷却的按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import COOLDOWN_KEY
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if key != COOLDOWN_KEY:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
