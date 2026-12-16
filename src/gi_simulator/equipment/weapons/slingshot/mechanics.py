"""弹弓：按箭矢飞行时间提升或降低普攻与重击伤害。"""
from gi_simulator.catalog.characters import CHASCA, TARTAGLIA
from gi_simulator.extensions.registry import equipment_input
from gi_simulator.models import Buff
from ...explanation import collected, observe
from ...types import EquipmentEffect
from ..amos_bow.mechanics import travel_frames as default_travel_frames
from ..builds import resolve_weapon_properties
from .definition import FAST_TRAVEL_LIMIT_FRAMES, SOURCE, TIMEOUT_PENALTY


def hit_damage_bonus(context, request, skill, hit_context):
    if skill.reaction_damage is not None or skill.damage_type not in ('normal', 'charged'):
        return []
    owner = context.character.id
    if owner == TARTAGLIA.character_id and skill.source is not None and skill.source.key.startswith('melee_'):
        observe(SOURCE, 'bonus', owner_id=owner, reason='tartaglia_melee')
        return []
    if owner == CHASCA.character_id and skill.nightsoul:
        observe(SOURCE, 'bonus', owner_id=owner, reason='chasca_nightsoul')
        return []

    inp = equipment_input(hit_context, owner, SOURCE, hit=True)
    frames = inp.travel_frames if (inp is not None and inp.travel_frames is not None) else default_travel_frames(skill)
    meta, _, _, (fast_bonus,) = resolve_weapon_properties(context.weapon)
    bonus = fast_bonus if frames <= FAST_TRAVEL_LIMIT_FRAMES else TIMEOUT_PENALTY
    label = '近距增伤' if frames <= FAST_TRAVEL_LIMIT_FRAMES else '超时减伤'
    return [collected(
        Buff(name=f'{meta["name"]}·{label}', damage_bonus=bonus, damage_types=[skill.damage_type]),
        SOURCE, 'bonus', owner_id=owner,
    )]


class Slingshot(EquipmentEffect):
    def hit_buffs(self, context, request, skill, hit_context):
        return hit_damage_bonus(context, request, skill, hit_context)
