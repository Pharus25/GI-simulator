"""凝雪沉心：按队伍中冰/雷角色数提供元素精通与攻击力，辉映·星烁时改为元素精通与星烁增伤。"""
from enka.enums.gi import Element
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.reactions import ReactionModifier
from ...explanation import collected, effect_origin
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import BUFF_NAME, MAX_COUNTED_MEMBERS, SOURCE

STELLAR_REACTIONS = frozenset({Reaction.STELLAR_CONDUCT, Reaction.STELLAR_SWIRL})


def _count_cryo_electro(party):
    cryo = sum(1 for member in party if member.character.element == Element.CRYO)
    electro = sum(1 for member in party if member.character.element == Element.ELECTRO)
    cryo = min(cryo, MAX_COUNTED_MEMBERS)
    electro = min(electro, MAX_COUNTED_MEMBERS - cryo)
    return cryo, electro


def collect_buffs(context, request):
    cryo, electro = _count_cryo_electro(request.party)
    total = cryo + electro
    if total == 0:
        return []
    identity = context.character.id
    meta, _, _, (cryo_em, electro_atk, rad_em, rad_stellar) = resolve_weapon_properties(context.weapon)
    if request.radiance.get(identity) is not None:
        stellar_name = f'{meta["name"]}·{BUFF_NAME}·星烁'
        origin = effect_origin(SOURCE, 'radiance', identity)
        return [collected(
            Buff(
                name=stellar_name,
                elemental_mastery=rad_em * total,
                reaction_modifiers=[ReactionModifier(
                    name=stellar_name,
                    origin=origin,
                    reactions=set(STELLAR_REACTIONS),
                    damage_bonus=rad_stellar * total,
                )],
            ),
            SOURCE, 'radiance', owner_id=identity,
        )]
    return [collected(
        Buff(
            name=f'{meta["name"]}·{BUFF_NAME}',
            elemental_mastery=cryo_em * cryo,
            attack_percent=electro_atk * electro,
        ),
        SOURCE, 'normal', owner_id=identity,
    )]


class WintersHeavyHeart(EquipmentEffect):
    def party_buffs(self, context, request, index):
        if request.party[index].character.id != context.character.id:
            return []
        return collect_buffs(context, request)
