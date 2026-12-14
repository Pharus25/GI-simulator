"""钟剑：45 秒限频的按帧到期（护盾本身由护盾系统管理并在结束时发出 ShieldEndEvent）。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import ICD_KEY
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if key != ICD_KEY:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
