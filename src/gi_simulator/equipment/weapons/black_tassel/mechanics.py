"""黑缨枪：显式指定敌人为史莱姆时提升伤害。"""
from gi_simulator.models import Buff
from ...explanation import collected, observe
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import PASSIVE_NAME, SOURCE


def hit_damage_bonus(context, request, skill, hit_context):
    owner = context.character.id
    inputs = request.equipment_inputs.get(owner, {}).get(SOURCE)
    if not ((inputs and inputs.slime_enemy) or request.enemy.slime):
        observe(SOURCE, 'damage_bonus', owner_id=owner, reason='not_slime_enemy')
        return []
    meta, _, _, (bonus,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', damage_bonus=bonus),
        SOURCE, 'damage_bonus', owner_id=owner,
    )]


class BlackTassel(EquipmentEffect):
    def hit_buffs(self, context, request, skill, hit_context):
        return hit_damage_bonus(context, request, skill, hit_context)
