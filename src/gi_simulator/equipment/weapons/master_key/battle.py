"""万能钥匙：12 秒元素精通增益到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import BUFF_KEY
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if key != BUFF_KEY:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
