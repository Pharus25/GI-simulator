"""「裁叶」持续时间与获得间隔的按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import WINDOW_KEY, ICD_KEY
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if key not in (WINDOW_KEY, ICD_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
