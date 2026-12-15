"""悬黎千钧：按同/异元素队友人数常驻提升元素精通与攻击力。"""
from gi_simulator.models import Buff
from ...explanation import collected, observe
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import MAX_STACKS, PASSIVE_NAME, SOURCE


def party_element_buffs(context, request, index):
    holder = context.character
    owner = holder.id
    if request.party[index].character.id != owner:
        return []
    same_count = sum(
        1 for member in request.party
        if member.character.id != owner and member.character.element == holder.element
    )
    diff_count = sum(
        1 for member in request.party
        if member.character.id != owner and member.character.element != holder.element
    )
    same = min(MAX_STACKS, same_count)
    different = min(MAX_STACKS - same, diff_count)
    if not same and not different:
        observe(SOURCE, 'party_stats', owner_id=owner, reason='no_teammates')
        return []
    meta, _, _, (em_per_stack, atk_per_stack) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(
            name=f'{meta["name"]}·{PASSIVE_NAME}',
            elemental_mastery=em_per_stack * same,
            attack_percent=atk_per_stack * different,
        ),
        SOURCE, 'party_stats', owner_id=owner,
    )]


class JadeVista(EquipmentEffect):
    def party_buffs(self, context, request, index):
        return party_element_buffs(context, request, index)
