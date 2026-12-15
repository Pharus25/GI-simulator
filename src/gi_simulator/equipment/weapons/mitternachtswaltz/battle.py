"""幽夜华尔兹：两个 5 秒增伤窗口与 2 帧命中限频到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import ICD_KEY, NORMAL_BUFF_KEY, SKILL_BUFF_KEY
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if key not in (SKILL_BUFF_KEY, NORMAL_BUFF_KEY, ICD_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
