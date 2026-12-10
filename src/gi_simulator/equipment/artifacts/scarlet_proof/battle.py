"""星扩散后窗口的按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import WINDOW_KEY


def expire_state(ctx, key, target):
    if key != WINDOW_KEY:
        return False
    ctx.equipment_state().active = False
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
