"""神射手之誓：命中要害时提升伤害（不限伤害类型与前后台）。"""
from gi_simulator.extensions.registry import equipment_input
from gi_simulator.models import Buff
from ...explanation import collected, observe
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import PASSIVE_NAME, SOURCE


def hit_weak_point_bonus(context, request, skill, hit_context):
    if skill.reaction_damage is not None:
        return []
    identity = context.character.id
    params = getattr(request.action, 'params', {})
    hit_inp = equipment_input(hit_context, identity, SOURCE, hit=True)
    req_inp = equipment_input(request, identity, SOURCE, hit=False)
    weak_point = (
        params.get('weakspot', 0) == 1
        or bool(hit_inp and hit_inp.weak_point_hit)
        or bool(req_inp and req_inp.weak_point_hit)
    )
    if not weak_point:
        observe(SOURCE, 'weak_point', owner_id=identity, reason='not_weak_point')
        return []
    meta, _, _, (bonus,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', damage_bonus=bonus),
        SOURCE, 'weak_point', owner_id=identity,
    )]


class SharpshootersOath(EquipmentEffect):
    def hit_buffs(self, context, request, skill, hit_context):
        return hit_weak_point_bonus(context, request, skill, hit_context)
