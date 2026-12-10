"""纯 Buff 构造；条件判断与资源消耗由 mechanics 负责。"""
from enka.enums.gi import Element
from gi_simulator.catalog.characters import XINGQIU
from gi_simulator.models.buffs import Buff
from gi_simulator.engine.action_log import register_buff_source
from .definition import A4_NAME, C2_NAME, A4_HYDRO_BONUS

SOURCE = 'character:xingqiu'
ID = XINGQIU.character_id


def _register(buff, rule):
    return register_buff_source(buff, SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def a4_hydro() -> Buff:
    return _register(Buff(name=A4_NAME, elemental_damage_bonus={Element.HYDRO: A4_HYDRO_BONUS}), 'a4_hydro')


def c2_shred(amount: float) -> Buff:
    return _register(Buff(name=C2_NAME, elemental_resistance_shred={Element.HYDRO: amount}), 'c2_shred')
