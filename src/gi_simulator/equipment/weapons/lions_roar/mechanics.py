"""匣里龙吟与同效果武器：敌人处于特定元素附着时提升伤害。"""
from gi_simulator.models import Buff
from ...types import EquipmentEffect
from ...explanation import collected, observe
from ..builds import resolve_weapon_properties
from .definition import WEAPON_SPECS

AFFECTED_AURAS = WEAPON_SPECS['lionsroar']['auras']


def hit_damage_bonus(context, request, skill, hit_context):
    key = context.weapon.key
    source = f'weapon:{key}'
    spec = WEAPON_SPECS[key]
    owner = context.character.id
    auras = hit_context.enemy_auras
    if auras is None:
        observe(source, 'damage_bonus', owner_id=owner, reason='enemy_auras_not_provided')
        return []
    if not any(aura in auras for aura in spec['auras']):
        observe(source, 'damage_bonus', owner_id=owner, reason=spec['reason'])
        return []
    meta, _, _, (bonus,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{spec["passive_name"]}', damage_bonus=bonus),
        source,
        'damage_bonus',
        owner_id=owner,
    )]


class LionsRoar(EquipmentEffect):
    """在命中时按敌人元素附着状态实时增伤。"""

    def hit_buffs(self, context, request, skill, hit_context):
        return hit_damage_bonus(context, request, skill, hit_context)
