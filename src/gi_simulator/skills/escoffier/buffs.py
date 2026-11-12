"""纯 Buff 构造；条件判断与资源消耗由 mechanics 负责。"""
from enka.enums.gi import Element
from gi_simulator.catalog.characters import ESCOFFIER
from gi_simulator.models.buffs import Buff
from gi_simulator.engine.action_log import register_buff_source

def cryo_critical_bonus(name) -> Buff:
    """构造元素效果，不读写战斗状态。"""
    return register_buff_source(
        Buff(name=name, elemental_crit_damage={Element.CRYO: 60}),
        'character:escoffier',
        'character:escoffier.c1_cast',
        owner_id=ESCOFFIER.character_id
    )


def inspiration_shred(amount, text) -> Buff:
    """构造元素效果，不读写战斗状态。"""
    return register_buff_source(Buff(
                        name=text['passive2']['name'],
                        elemental_resistance_shred={Element.HYDRO: amount, Element.CRYO: amount},
                    ), 'character:escoffier', 'character:escoffier.inspiration', owner_id=ESCOFFIER.character_id)
