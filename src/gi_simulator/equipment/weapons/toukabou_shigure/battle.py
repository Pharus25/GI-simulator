"""东花坊时雨：10 秒「纸伞作祟」与 15 秒限频到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import DEBUFF_KEY, ICD_KEY
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if key not in (DEBUFF_KEY, ICD_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
