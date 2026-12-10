"""千夜浮梦：按队伍元素构成的常驻提升；只读查询，不需要状态。"""
from gi_simulator.models import Buff
from ...types import EquipmentEffect
from ...explanation import collected
from ..builds import resolve_weapon_properties
from .definition import SOURCE, MAX_STACKS


def _party_buffs(context, request, index):
    meta, _, _, (same_em, other_bonus, party_em) = resolve_weapon_properties(context.weapon)
    holder = context.character
    owner = holder.id
    members = [m.character for m in request.party]
    if members[index].id != owner:
        return [collected(Buff(name=f'{meta["name"]}·队伍', elemental_mastery=party_em), SOURCE, 'party', owner_id=owner)]
    others = [c for c in members if c.id != owner]
    same = min(MAX_STACKS, sum(c.element == holder.element for c in others))
    different = min(MAX_STACKS, len(others) - sum(c.element == holder.element for c in others))
    buffs = []
    if same:
        buffs.append(collected(Buff(name=f'{meta["name"]}·同元素', elemental_mastery=same_em * same), SOURCE, 'self',
                               owner_id=owner))
    if different:
        buffs.append(collected(Buff(name=f'{meta["name"]}·异元素',
                                    elemental_damage_bonus={holder.element: other_bonus * different}),
                               SOURCE, 'self', owner_id=owner))
    return buffs


def party_mastery_buffs(context, request, index):
    return _party_buffs(context, request, index)


class AThousandFloatingDreams(EquipmentEffect):
    def party_buffs(self, context, request, index):
        return party_mastery_buffs(context, request, index)
