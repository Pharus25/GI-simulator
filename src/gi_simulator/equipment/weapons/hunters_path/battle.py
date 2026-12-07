"""猎人之径：无休止的狩猎十秒持续时间与十二秒冷却到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import HUNT_KEY, ICD_KEY
from .mechanics import expire_in_place


def expire_state(ctx, window_key, target):
    if window_key not in (HUNT_KEY, ICD_KEY):
        return False
    expire_in_place(ctx.equipment_state(), window_key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
