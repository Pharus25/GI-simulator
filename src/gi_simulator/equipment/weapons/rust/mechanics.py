"""弓藏：普通攻击伤害提升，重击伤害下降；只读查询。"""
from gi_simulator.models import Buff
from ...explanation import collected
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import CHARGED_DAMAGE_PENALTY_PERCENT, PASSIVE_NAME, SOURCE


def hit_buffs(context, request, skill, hit_context):
    if skill.reaction_damage is not None:
        return []
    if skill.damage_type == 'normal':
        meta, _, _, (normal_bonus,) = resolve_weapon_properties(context.weapon)
        return [collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}',
                damage_bonus=normal_bonus,
                damage_types=['normal'],
            ),
            SOURCE, 'bonus', owner_id=context.character.id,
        )]
    if skill.damage_type == 'charged':
        meta = resolve_weapon_properties(context.weapon)[0]
        return [collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}',
                damage_bonus=CHARGED_DAMAGE_PENALTY_PERCENT,
                damage_types=['charged'],
            ),
            SOURCE, 'bonus', owner_id=context.character.id,
        )]
    return []


class Rust(EquipmentEffect):
    def hit_buffs(self, context, request, skill, hit_context):
        return hit_buffs(context, request, skill, hit_context)
