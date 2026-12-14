"""熔猎异端之刃：14 秒增益窗口与 14 秒限频的按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import ICD_KEY, WINDOW_KEY
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if key != WINDOW_KEY and key != ICD_KEY:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
