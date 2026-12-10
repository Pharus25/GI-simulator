"""纯 Buff 构造；条件判断与资源消耗由 mechanics 负责。"""
from enka.enums.gi import Element
from gi_simulator.catalog.characters import CITLALI
from gi_simulator.models.buffs import Buff
from gi_simulator.engine.action_log import register_buff_source
from .definition import (A1_NAME, C2_NAME, C6_NAME, C6_STACK_NAME, C6_PYRO_HYDRO_PER_STACK,
                         C6_SELF_DAMAGE_PER_STACK)

SOURCE = 'character:citlali'
ID = CITLALI.character_id


def _register(buff, rule):
    return register_buff_source(buff, SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def a1_shred(amount: float) -> Buff:
    return _register(Buff(name=A1_NAME, elemental_resistance_shred={Element.PYRO: amount, Element.HYDRO: amount}),
                     'a1_shred')


def c2_mastery(amount: float) -> Buff:
    return _register(Buff(name=C2_NAME, elemental_mastery=amount), 'c2_mastery')


def c6_party_bonus(stacks: float) -> Buff:
    bonus = C6_PYRO_HYDRO_PER_STACK * stacks
    return _register(Buff(name=f'{C6_NAME}·{C6_STACK_NAME}',
                          elemental_damage_bonus={Element.PYRO: bonus, Element.HYDRO: bonus}), 'c6_stacks')


def c6_self_bonus(stacks: float) -> Buff:
    return _register(Buff(name=f'{C6_NAME}·增伤', damage_bonus=C6_SELF_DAMAGE_PER_STACK * stacks), 'c6_stacks')
