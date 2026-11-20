"""忠忱之风、叛弃之风与能量限频的按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import DEVOTION_KEY, DEFIANCE_KEY, ENERGY_ICD_KEY
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if key not in (DEVOTION_KEY, DEFIANCE_KEY, ENERGY_ICD_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
