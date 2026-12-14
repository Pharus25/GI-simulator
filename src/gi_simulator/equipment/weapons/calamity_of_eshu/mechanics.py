"""厄水之祸：装备者在场且处于护盾庇护下时，普通攻击和重击伤害与暴击率提升。"""
from gi_simulator.models import Buff
from ...explanation import collected, observe
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import DAMAGE_TYPES, PASSIVE_NAME, SOURCE


def hit_shielded_buffs(context, request, skill, hit_context):
    owner = context.character.id
    if skill.damage_type not in DAMAGE_TYPES:
        return []
    if not (request.shielded and request.party[request.active_index].character.id == owner):
        observe(SOURCE, 'shielded_bonus', owner_id=owner, reason='holder_not_shielded')
        return []
    meta, _, _, (dmg_bonus, crit_rate) = resolve_weapon_properties(context.weapon)
    return [
        collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}',
                damage_bonus=dmg_bonus,
                crit_rate=crit_rate,
                damage_types=list(DAMAGE_TYPES),
            ),
            SOURCE,
            'shielded_bonus',
            owner_id=owner,
        )
    ]


class CalamityOfEshu(EquipmentEffect):
    def hit_buffs(self, context, request, skill, hit_context):
        return hit_shielded_buffs(context, request, skill, hit_context)
