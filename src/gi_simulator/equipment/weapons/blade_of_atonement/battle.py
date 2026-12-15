"""救赎之斩：12 秒元素精通与攻击力窗口到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import ATK_KEY, EM_KEY
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if key not in (EM_KEY, ATK_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
