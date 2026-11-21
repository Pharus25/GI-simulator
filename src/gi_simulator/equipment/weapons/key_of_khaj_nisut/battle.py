"""宏大诗篇、队伍精通与限频的按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .mechanics import STACK_KEY, PARTY_KEY, ICD_KEY, expire_in_place


def expire_state(ctx, key, target):
    if key not in (STACK_KEY, PARTY_KEY, ICD_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
