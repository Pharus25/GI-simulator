"""白湖冬羽：独立层、叠层间隔与回能间隔的按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import ENERGY_ICD_KEY, STACK_ICD_KEY, STACK_PREFIX
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if key != STACK_ICD_KEY and key != ENERGY_ICD_KEY and not key.startswith(STACK_PREFIX):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
