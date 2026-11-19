"""芙宁娜的纯增益构造；输入为已解析的数值。"""
from gi_simulator.catalog.characters import FURINA
from gi_simulator.models.buffs import Buff
from gi_simulator.engine.action_log import register_buff_source
from .definition import FANFARE_STATE_NAME, SALON_PASSIVE_NAME


def fanfare_bonus(fanfare: float, damage_per_point: float, healing_per_point: float) -> Buff:
    """普世欢腾：气氛值分别转为增伤与受治疗加成。"""
    return register_buff_source(Buff(name=FANFARE_STATE_NAME, damage_bonus=fanfare * damage_per_point * 100,
        incoming_healing_bonus=fanfare * healing_per_point * 100), 'character:furina', 'character:furina.fanfare', owner_id=FURINA.character_id)


def overflow_hp_bonus(overflow: float) -> Buff:
    return register_buff_source(Buff(name="芙宁娜二命", hp_percent=overflow * .35),
        'character:furina', 'character:furina.c2_overflow', owner_id=FURINA.character_id)


def salon_hp_bonus(hp: float) -> Buff:
    return register_buff_source(Buff(name=SALON_PASSIVE_NAME, damage_bonus=min(28, hp / 1000 * .7), damage_types=['skill']),
        'character:furina', 'character:furina.a4_salon', owner_id=FURINA.character_id)
