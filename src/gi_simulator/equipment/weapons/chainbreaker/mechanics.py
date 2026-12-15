"""碎链：按队伍中纳塔角色或异元素角色数量常驻提升攻击力与元素精通；只读查询。"""
from gi_simulator.catalog.affiliations import is_natlan
from gi_simulator.models import Buff
from ...explanation import collected, observe
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import EM_THRESHOLD, PASSIVE_NAME, SOURCE


def chainbreaker_buffs(context, request, index):
    identity = context.character.id
    holder_index = next((i for i, m in enumerate(request.party) if m.character.id == identity), None)
    if holder_index is None or index != holder_index:
        return []
    holder_element = context.character.element
    stacks = sum(
        1
        for member in request.party
        if is_natlan(member.character) or member.character.element != holder_element
    )
    if stacks <= 0:
        observe(SOURCE, 'chainbreaker', owner_id=identity, reason='no_matching_members')
        return []
    meta, _, _, (atk_per_stack, em_bonus) = resolve_weapon_properties(context.weapon)
    em = em_bonus if stacks >= EM_THRESHOLD else 0.0
    return [
        collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}×{stacks}',
                attack_percent=atk_per_stack * stacks,
                elemental_mastery=em,
            ),
            SOURCE,
            'chainbreaker',
            owner_id=identity,
        )
    ]


class ChainBreaker(EquipmentEffect):
    def party_buffs(self, context, request, index):
        return chainbreaker_buffs(context, request, index)
