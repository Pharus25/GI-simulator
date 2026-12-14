"""匣里龙吟：敌人处于火或雷元素附着时提升伤害。"""
from gi_simulator.models import Buff
from ...types import EquipmentEffect
from ...explanation import collected, observe
from ..builds import resolve_weapon_properties
from .definition import SOURCE

AFFECTED_AURAS = ('pyro', 'electro', 'burning')


def hit_damage_bonus(context, request, skill, hit_context):
    owner = context.character.id
    auras = hit_context.enemy_auras
    if auras is None:
        observe(SOURCE, 'damage_bonus', owner_id=owner, reason='enemy_auras_not_provided')
        return []
    if not any(aura in auras for aura in AFFECTED_AURAS):
        observe(SOURCE, 'damage_bonus', owner_id=owner, reason='enemy_not_affected_by_pyro_or_electro')
        return []
    meta, _, _, (bonus,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·踏火息雷', damage_bonus=bonus),
        SOURCE,
        'damage_bonus',
        owner_id=owner,
    )]


class LionsRoar(EquipmentEffect):
    """在命中时按敌人火/雷元素附着状态实时增伤。"""

    def hit_buffs(self, context, request, skill, hit_context):
        return hit_damage_bonus(context, request, skill, hit_context)
