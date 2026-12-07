"""天空之翼：常驻暴击伤害与小范围物理伤害构造（按帧触发见 battle.py）。"""
from enka.enums.gi import Element
from gi_simulator.models import Buff, Skill
from ...types import EquipmentEffect
from ...explanation import collected
from ..builds import resolve_weapon_properties
from .definition import PASSIVE_NAME, PROC_MULTIPLIER, SOURCE


def collect_passive_buffs(context):
    meta, _, _, (crit_damage, _, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=meta['name'], crit_damage=crit_damage), SOURCE, 'crit_damage',
                      owner_id=context.character.id)]


def harp_proc_damage(weapon):
    """一次小范围物理伤害：125% 攻击力，不属于普攻/重击/战技/爆发。"""
    meta, _, _, _ = resolve_weapon_properties(weapon)
    return Skill(name=f'{meta["name"]}·{PASSIVE_NAME}', multiplier=PROC_MULTIPLIER, element=Element.NONE)


class SkywardHarp(EquipmentEffect):
    """只实现需要的阶段：collect_buffs 返回常驻暴击伤害。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)
