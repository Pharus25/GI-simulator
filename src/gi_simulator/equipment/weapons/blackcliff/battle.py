"""黑岩系列武器：每层 30 秒独立到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import STACK_KEY_PREFIX
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if not key.startswith(STACK_KEY_PREFIX):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
