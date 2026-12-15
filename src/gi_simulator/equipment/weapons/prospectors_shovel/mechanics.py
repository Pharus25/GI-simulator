"""掘金之锹：感电与月感电反应伤害提升，月兆·满辉时额外提升。"""
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.skills.lunar import moonsign_level
from ...explanation import collected
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import MOONSIGN_THRESHOLD, PASSIVE_NAME, SOURCE


def collect_passive_buffs(context, request):
    meta, _, _, (ec_bonus, lc_bonus, ascendant_lc_bonus) = resolve_weapon_properties(context.weapon)
    total_lc = lc_bonus + (ascendant_lc_bonus if moonsign_level(request) >= MOONSIGN_THRESHOLD else 0)
    return [
        collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}',
                reaction_modifiers=[
                    ReactionModifier(
                        name=f'{meta["name"]}·感电',
                        reactions={Reaction.ELECTRO_CHARGED},
                        damage_bonus=ec_bonus,
                    ),
                    ReactionModifier(
                        name=f'{meta["name"]}·月感电',
                        reactions={Reaction.LUNAR_CHARGED},
                        damage_bonus=total_lc,
                    ),
                ],
            ),
            SOURCE,
            'reaction_bonus',
            owner_id=context.character.id,
        )
    ]


class ProspectorsShovel(EquipmentEffect):
    def party_buffs(self, context, request, index):
        if request.party[index].character.id != context.character.id:
            return []
        return collect_passive_buffs(context, request)
