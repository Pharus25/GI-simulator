"""纯 Buff 构造；条件判断与资源消耗由 mechanics 负责。"""
from gi_simulator.catalog.characters import KAEDEHARAKAZUHA
from gi_simulator.models.buffs import Buff
from gi_simulator.engine.action_log import ELEMENT_LABELS, register_buff_source
from .definition import A4_NAME, C2_NAME, C6_NAME

SOURCE = 'character:kaedeharakazuha'
ID = KAEDEHARAKAZUHA.character_id


def _register(buff, rule):
    return register_buff_source(buff, SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def a4_element_bonus(element: str, percent: float) -> Buff:
    return _register(Buff(name=f'{A4_NAME}·{ELEMENT_LABELS[element]}', elemental_damage_bonus={element: percent}), 'a4_bonus')


def c2_mastery(amount: float) -> Buff:
    return _register(Buff(name=C2_NAME, elemental_mastery=amount), 'c2_mastery')


def c6_damage(percent: float) -> Buff:
    return _register(Buff(name=C6_NAME, damage_bonus=percent, damage_types=['normal', 'charged', 'plunge']),
                     'c6_infusion')
