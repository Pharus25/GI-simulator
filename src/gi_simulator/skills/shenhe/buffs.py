"""纯 Buff 构造；条件判断与资源消耗由 mechanics 负责。"""
from enka.enums.gi import Element
from gi_simulator.catalog.characters import SHENHE
from gi_simulator.models.buffs import Buff
from gi_simulator.engine.action_log import register_buff_source
from .definition import (A1_NAME, A4_NAME, BURST_NAME, C2_NAME, MANTRA_NAME, A1_CRYO_BONUS,
                         A4_DAMAGE_BONUS, A4_PRESS_TYPES, A4_HOLD_TYPES, C2_CRYO_CRIT_DAMAGE,
                         C4_BONUS_PER_STACK)

SOURCE = 'character:shenhe'
ID = SHENHE.character_id


def _register(buff, rule):
    return register_buff_source(buff, SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def field_cryo_bonus() -> Buff:
    return _register(Buff(name=A1_NAME, elemental_damage_bonus={Element.CRYO: A1_CRYO_BONUS}), 'a1_field')


def field_cryo_crit_damage() -> Buff:
    return _register(Buff(name=C2_NAME, elemental_crit_damage={Element.CRYO: C2_CRYO_CRIT_DAMAGE}), 'c2_field')


def seal_bonus(hold: bool) -> Buff:
    suffix, types = ('长按', A4_HOLD_TYPES) if hold else ('点按', A4_PRESS_TYPES)
    return _register(Buff(name=f'{A4_NAME}·{suffix}', damage_bonus=A4_DAMAGE_BONUS, damage_types=list(types)),
                     'a4_hold' if hold else 'a4_press')


def burst_shred(amount: float) -> Buff:
    """amount 为百分点。"""
    return _register(Buff(name=f'{BURST_NAME}·抗性降低',
                          elemental_resistance_shred={Element.CRYO: amount, Element.NONE: amount}), 'burst_field')


def mantra_bonus(stacks: int) -> Buff:
    return _register(Buff(name=f'{MANTRA_NAME}·{stacks}层', damage_bonus=C4_BONUS_PER_STACK * stacks,
                          damage_types=['skill']), 'c4_consume')
