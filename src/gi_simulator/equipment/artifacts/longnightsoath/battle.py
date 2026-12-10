"""永照的流辉各层与三种来源间隔的按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .mechanics import STACK_PREFIX, ICD_PREFIX, expire_in_place


def expire_state(ctx, key, target):
    if not key.startswith((STACK_PREFIX, ICD_PREFIX)):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
