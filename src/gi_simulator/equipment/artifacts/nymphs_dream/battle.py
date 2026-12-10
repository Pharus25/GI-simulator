"""镜中水仙各层的按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import STACK_KEYS
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if key not in STACK_KEYS.values():
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
