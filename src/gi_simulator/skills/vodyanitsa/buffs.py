"""纯 Buff 构造；条件判断与资源消耗由 mechanics 负责。"""
from gi_simulator.catalog.characters import VODYANITSA
from gi_simulator.models.buffs import Buff
from gi_simulator.engine.action_log import register_buff_source
from .definition import (C1_NAME, C4_NAME, C6_NAME, DUET_NAME, SONG_NAME, C1_ATTACK_PER_HP,
                         C2_CRIT_DAMAGE, C4_HP_PERCENT, C6_DAMAGE_BONUS)

def healing_layer_hp_bonus(layer_count: int) -> Buff:
    """构造四命生命上限层数，不读写战斗状态。"""
    return register_buff_source(
        Buff(name=C4_NAME, hp_percent=C4_HP_PERCENT * layer_count),
        'character:vodyanitsa',
        'character:vodyanitsa.c4_hp_layer',
        owner_id=VODYANITSA.character_id
    )


def duet_critical_bonus() -> Buff:
    """构造黑与白的双音，不读写战斗状态。"""
    return register_buff_source(
        Buff(name=DUET_NAME, elemental_crit_damage={'hydro': C2_CRIT_DAMAGE, 'cryo': C2_CRIT_DAMAGE}),
        'character:vodyanitsa',
        'character:vodyanitsa.c2_duet',
        owner_id=VODYANITSA.character_id
    )


def eternal_song_bonus() -> Buff:
    """构造永不落幕的盛歌，不读写战斗状态。"""
    return register_buff_source(
        Buff(name=C6_NAME, elemental_damage_bonus={'hydro': C6_DAMAGE_BONUS, 'cryo': C6_DAMAGE_BONUS}),
        'character:vodyanitsa',
        'character:vodyanitsa.c6_song',
        owner_id=VODYANITSA.character_id
    )


def song_burst_bonus(damage_bonus: float) -> Buff:
    """构造遥久之歌·爆发增伤，不读写战斗状态。"""
    return register_buff_source(Buff(name=f'{SONG_NAME}·爆发增伤', damage_bonus=damage_bonus,
                                damage_types=['burst']), 'character:vodyanitsa', 'character:vodyanitsa.song_burst', owner_id=VODYANITSA.character_id)


SHRED_NAMES = {'water_ice_shred': '水冰减抗', 'anemo_shred': '风减抗'}


def elemental_shred(amount, key, elements) -> Buff:
    """构造元素效果，不读写战斗状态。"""
    return register_buff_source(
        Buff(name=f'沃雅妮莎·{SHRED_NAMES.get(key, key)}', elemental_resistance_shred={e: amount for e in elements}),
        'character:vodyanitsa',
        'character:vodyanitsa.resistance_shred',
        owner_id=VODYANITSA.character_id
    )


def spotlight_attack_bonus(hp) -> Buff:
    """构造聚光灯下的水华，不读写战斗状态。"""
    return register_buff_source(
        Buff(name=C1_NAME, flat_attack=hp * C1_ATTACK_PER_HP),
        'character:vodyanitsa',
        'character:vodyanitsa.c1_spotlight',
        owner_id=VODYANITSA.character_id
    )
