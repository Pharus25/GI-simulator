"""苇海信标：战技命中与受伤攻击力增益的按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import SKILL_WINDOW_KEY, DAMAGED_WINDOW_KEY
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if key not in (SKILL_WINDOW_KEY, DAMAGED_WINDOW_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
