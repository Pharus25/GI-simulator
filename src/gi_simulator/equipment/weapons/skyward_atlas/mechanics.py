"""天空之卷：常驻全元素伤害加成与高天流云物理伤害构造（按帧触发见 battle.py）。"""
from enka.enums.gi import Element
from gi_simulator.models import Buff, Skill
from ...types import EquipmentEffect
from ...explanation import collected
from ..builds import resolve_weapon_properties
from .definition import PASSIVE_NAME, SOURCE


def collect_passive_buffs(context):
    meta, _, _, (elemental_dmg, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=meta['name'], all_elemental_damage_bonus=elemental_dmg), SOURCE, 'elemental_damage',
                      owner_id=context.character.id)]


def cloud_proc_damage(weapon):
    """高天流云的单次主动攻击：物理伤害，不属于普攻/重击/战技/爆发。"""
    meta, _, _, (_, cloud_mult) = resolve_weapon_properties(weapon)
    return Skill(name=f'{meta["name"]}·{PASSIVE_NAME}', multiplier=cloud_mult, element=Element.NONE)


class SkywardAtlas(EquipmentEffect):
    """只实现需要的阶段：collect_buffs 返回常驻全元素伤害加成。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)
