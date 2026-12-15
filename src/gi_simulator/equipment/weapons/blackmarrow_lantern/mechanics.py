"""乌髓孑灯：常驻提升装备者的绽放与直接月绽放伤害，月兆·满辉额外提升。"""
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.skills.lunar import moonsign_level
from ...explanation import collected, effect_origin
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import PASSIVE_NAME, SOURCE


def collect_passive_buffs(context, request):
    meta, _, _, (bloom_bonus, lunar_bonus, gleam_bonus) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    ascendant_gleam = moonsign_level(request) >= 2
    total_lunar = lunar_bonus + (gleam_bonus if ascendant_gleam else 0)
    bloom_origin = effect_origin(SOURCE, 'bloom', identity)
    lunar_origin = effect_origin(SOURCE, 'lunar_bloom', identity)
    return [
        collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}·绽放',
                reaction_modifiers=[ReactionModifier(
                    name=f'{meta["name"]}·绽放',
                    origin=bloom_origin,
                    reactions={Reaction.BLOOM},
                    damage_bonus=bloom_bonus,
                )],
            ),
            SOURCE, 'bloom', owner_id=identity,
        ),
        collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}·月绽放',
                reaction_modifiers=[ReactionModifier(
                    name=f'{meta["name"]}·月绽放',
                    origin=lunar_origin,
                    reactions={Reaction.LUNAR_BLOOM},
                    damage_bonus=total_lunar,
                )],
            ),
            SOURCE, 'lunar_bloom', owner_id=identity,
        ),
    ]


class BlackmarrowLantern(EquipmentEffect):
    def party_buffs(self, context, request, index):
        if request.party[index].character.id != context.character.id:
            return []
        return collect_passive_buffs(context, request)
