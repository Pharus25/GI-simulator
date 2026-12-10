"""真语秘匣：伪言之秘与真识之月按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import MOON_KEY, SECRET_KEY
from .mechanics import expire_in_place


def battle_adapter():
    def expire_state(ctx, window_key, target):
        if window_key not in (SECRET_KEY, MOON_KEY):
            return False
        expire_in_place(ctx.equipment_state(), window_key)
        return True

    return BattleAdapter(expire_state=expire_state)
