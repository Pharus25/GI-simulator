"""纯 Buff 构造；条件判断与资源消耗由 mechanics 负责。"""
from gi_simulator.catalog.characters import SKIRK
from gi_simulator.models.buffs import Buff
from gi_simulator.engine.action_log import register_buff_source

def extinction_attack_bonus() -> Buff:
    """构造坠渊·攻击力，不读写战斗状态。"""
    return register_buff_source(
        Buff(name='坠渊·攻击力', attack_percent=70),
        'character:skirk',
        'character:skirk.c2_attack',
        owner_id=SKIRK.character_id
    )


def crossing_attack_bonus(count) -> Buff:
    """构造流断·死河渡断，不读写战斗状态。"""
    return register_buff_source(
        Buff(name='流断·死河渡断', attack_percent=(0, 10, 20, 40)[count]),
        'character:skirk',
        'character:skirk.c4_attack',
        owner_id=SKIRK.character_id
    )


def wither_normal_bonus(value) -> Buff:
    """构造凋尽，不读写战斗状态。"""
    return register_buff_source(
        Buff(name='凋尽', damage_bonus=value * 100, damage_types=['normal']),
        'character:skirk',
        'character:skirk.wither',
        owner_id=SKIRK.character_id
    )
