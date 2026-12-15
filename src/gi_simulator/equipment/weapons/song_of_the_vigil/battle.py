"""戍望谣歌：9 秒回能限频与 12 秒攻击力窗口到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import ATK_KEY, ICD_KEY
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if key not in (ICD_KEY, ATK_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
