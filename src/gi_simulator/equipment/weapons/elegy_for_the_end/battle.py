"""终末嗟叹之诗：追思之符限频与二十秒冷却到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import COOLDOWN_KEY, SIGIL_ICD_KEY
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if key not in (SIGIL_ICD_KEY, COOLDOWN_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
