"""勘探钻机：30 秒团结标记与 15 秒限频到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import ICD_KEY, SYMBOL_KEY
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if key not in (SYMBOL_KEY, ICD_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
