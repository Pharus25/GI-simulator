"""苍翠猎弓：风之眼物理伤害构造（按帧触发见 battle.py）。"""
from enka.enums.gi import Element
from gi_simulator.models import Skill
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import PASSIVE_NAME


def cyclone_proc_damage(weapon):
    """单次风之眼物理伤害：不属于普攻/重击/战技/爆发，无元素附着。"""
    meta, _, _, (damage_from_attack, _) = resolve_weapon_properties(weapon)
    return Skill(name=f'{meta["name"]}·{PASSIVE_NAME}', multiplier=damage_from_attack, element=Element.NONE)


class TheViridescentHunt(EquipmentEffect):
    """被动伤害仅在按帧战斗中概率触发并调度。"""
