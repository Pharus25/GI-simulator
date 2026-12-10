"""纯 Buff 构造；条件判断与资源消耗由 mechanics 负责。"""
from enka.enums.gi import Element
from gi_simulator.catalog.characters import ESCOFFIER
from gi_simulator.models.buffs import Buff
from gi_simulator.engine.action_log import register_buff_source
from .definition import C1_NAME, INSPIRATION_NAME, C1_CRIT_DAMAGE

def cryo_critical_bonus() -> Buff:
    """构造元素效果，不读写战斗状态。"""
    return register_buff_source(
        Buff(name=C1_NAME, elemental_crit_damage={Element.CRYO: C1_CRIT_DAMAGE}),
        'character:escoffier',
        'character:escoffier.c1_cast',
        owner_id=ESCOFFIER.character_id
    )


def inspiration_shred(amount) -> Buff:
    """构造元素效果，不读写战斗状态。"""
    return register_buff_source(Buff(
                        name=INSPIRATION_NAME,
                        elemental_resistance_shred={Element.HYDRO: amount, Element.CRYO: amount},
                    ), 'character:escoffier', 'character:escoffier.inspiration', owner_id=ESCOFFIER.character_id)
