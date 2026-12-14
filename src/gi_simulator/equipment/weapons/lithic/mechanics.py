"""千岩系列武器：按队伍中璃月角色数量提升攻击力与暴击率；只读查询。"""
from gi_simulator.catalog.affiliations import is_liyue
from gi_simulator.models import Buff
from ...types import EquipmentEffect
from ...explanation import collected, observe
from ..builds import resolve_weapon_properties
from .definition import MAX_STACKS, PASSIVE_NAME


def party_liyue_buffs(context, request, index):
    source = f'weapon:{context.weapon.key}'
    identity = context.character.id
    holder_index = next((i for i, m in enumerate(request.party) if m.character.id == identity), None)
    if holder_index is None or index != holder_index:
        return []
    stacks = min(MAX_STACKS, sum(1 for member in request.party if is_liyue(member.character)))
    if not stacks:
        observe(source, 'liyue_party', owner_id=identity, reason='no_liyue_members')
        return []
    meta, _, _, (atk_per_stack, cr_per_stack) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(
            name=f'{meta["name"]}·{PASSIVE_NAME}×{stacks}',
            attack_percent=atk_per_stack * stacks,
            crit_rate=cr_per_stack * stacks,
        ),
        source, 'liyue_party', owner_id=identity,
    )]


class Lithic(EquipmentEffect):
    def party_buffs(self, context, request, index):
        return party_liyue_buffs(context, request, index)
