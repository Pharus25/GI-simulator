"""鹤鸣余音：全队下落增伤到期与 0.7 秒回能冷却恢复。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import BUFF_KEY, ENERGY_ICD_KEY
from .mechanics import expire_in_place


def battle_adapter():
    def expire_state(ctx, window_key, target):
        if window_key not in (BUFF_KEY, ENERGY_ICD_KEY):
            return False
        expire_in_place(ctx.equipment_state(), window_key)
        return True

    return BattleAdapter(expire_state=expire_state)
