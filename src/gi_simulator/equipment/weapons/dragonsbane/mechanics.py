"""匣里灭辰：对处于水或火元素影响下的敌人造成的伤害提高。"""
from gi_simulator.models import Buff
from ...explanation import collected, observe
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import AFFECTED_AURAS, PASSIVE_NAME, SOURCE


def hit_damage_bonus(context, request, skill, hit_context):
    owner = context.character.id
    auras = hit_context.enemy_auras
    if auras is None:
        observe(SOURCE, 'damage_bonus', owner_id=owner, reason='enemy_auras_not_provided')
        return []
    if not any(aura in auras for aura in AFFECTED_AURAS):
        observe(SOURCE, 'damage_bonus', owner_id=owner, reason='enemy_not_affected_by_hydro_or_pyro')
        return []
    meta, _, _, (bonus,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', damage_bonus=bonus),
        SOURCE,
        'damage_bonus',
        owner_id=owner,
    )]


class Dragonsbane(EquipmentEffect):
    def hit_buffs(self, context, request, skill, hit_context):
        return hit_damage_bonus(context, request, skill, hit_context)
