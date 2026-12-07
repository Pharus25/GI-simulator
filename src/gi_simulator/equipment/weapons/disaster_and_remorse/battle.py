"""灾悔：按帧战斗中的退场解除与窗口到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import (
    COOLDOWN_KEY,
    IRREPARABLE_KEY,
    NA_CA_ICD_KEY,
    PATH_KEY,
    SKILL_BURST_ICD_KEY,
    UNFORGIVABLE_KEY,
)
from .mechanics import clear_active_in_place, expire_in_place

_WINDOW_KEYS = (
    PATH_KEY,
    UNFORGIVABLE_KEY,
    IRREPARABLE_KEY,
    COOLDOWN_KEY,
    NA_CA_ICD_KEY,
    SKILL_BURST_ICD_KEY,
)


def battle_adapter():
    def before_switch(ctx):
        clear_active_in_place(ctx.equipment_state())

    def expire_state(ctx, window_key, target):
        if window_key not in _WINDOW_KEYS:
            return False
        expire_in_place(ctx.equipment_state(), window_key)
        return True

    return BattleAdapter(before_switch=before_switch, expire_state=expire_state)
