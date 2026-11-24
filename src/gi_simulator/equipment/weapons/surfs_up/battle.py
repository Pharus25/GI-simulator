"""炽夏效果、限频与溢出层的按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .mechanics import KEYS, expire_in_place


def expire_state(ctx, key, target):
    if key not in KEYS:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
