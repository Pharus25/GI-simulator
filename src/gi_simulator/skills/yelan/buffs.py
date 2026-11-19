"""纯 Buff 构造；条件判断与资源消耗由 mechanics 负责。"""
from gi_simulator.catalog.characters import YELAN
from gi_simulator.models.buffs import Buff
from gi_simulator.engine.action_log import register_buff_source
from .definition import A1_NAME, A4_NAME, C4_NAME

SOURCE = 'character:yelan'
ID = YELAN.character_id


def _register(buff, rule):
    return register_buff_source(buff, SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def a1_hp(percent: float) -> Buff:
    return _register(Buff(name=A1_NAME, hp_percent=percent), 'a1_hp')


def a4_damage(percent: float) -> Buff:
    return _register(Buff(name=A4_NAME, damage_bonus=percent), 'a4_bonus')


def c4_hp(percent: float) -> Buff:
    return _register(Buff(name=C4_NAME, hp_percent=percent), 'c4_hp')
