"""纯 Buff 构造；条件判断与资源消耗由 mechanics 负责。"""
from gi_simulator.catalog.characters import SKIRK
from gi_simulator.models.buffs import Buff
from gi_simulator.engine.action_log import register_buff_source
from .definition import (C2_NAME, C4_NAME, WITHER_NAME, DEATH_CROSSING_NAME,
                         C2_ATTACK_PERCENT, C4_ATTACK_PERCENT)

def extinction_attack_bonus() -> Buff:
    """构造二命攻击力加成，不读写战斗状态。"""
    return register_buff_source(
        Buff(name=f'{C2_NAME}·攻击力', attack_percent=C2_ATTACK_PERCENT),
        'character:skirk',
        'character:skirk.c2_attack',
        owner_id=SKIRK.character_id
    )


def crossing_attack_bonus(count) -> Buff:
    """构造四命死河渡断攻击力加成，不读写战斗状态。"""
    return register_buff_source(
        Buff(name=f'{C4_NAME}·{DEATH_CROSSING_NAME}', attack_percent=C4_ATTACK_PERCENT[count]),
        'character:skirk',
        'character:skirk.c4_attack',
        owner_id=SKIRK.character_id
    )


def wither_normal_bonus(value) -> Buff:
    """构造凋尽，不读写战斗状态。"""
    return register_buff_source(
        Buff(name=WITHER_NAME, damage_bonus=value * 100, damage_types=['normal']),
        'character:skirk',
        'character:skirk.wither',
        owner_id=SKIRK.character_id
    )
