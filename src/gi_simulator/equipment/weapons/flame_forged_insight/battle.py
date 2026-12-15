"""拾慧铸熔：15 秒精通加成与 15 秒限频到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import BUFF_KEY, ICD_KEY
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if key not in (BUFF_KEY, ICD_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
