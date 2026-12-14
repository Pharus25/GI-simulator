"""试作斩岩与白影剑：层数与限频的按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import INTERVALS
from .mechanics import expire_in_place

_KEYS = {f'{key}.{window}' for key in INTERVALS for window in ('stacks', 'icd')}


def expire_state(ctx, key, target):
    if key not in _KEYS:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
