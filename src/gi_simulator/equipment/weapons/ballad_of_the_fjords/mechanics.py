"""峡湾长歌：队伍中至少存在三种不同元素类型角色时常驻提升元素精通；只读查询。"""
from gi_simulator.models import Buff
from ...explanation import collected, observe
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import MIN_ELEMENTS, PASSIVE_NAME, SOURCE


def party_em_buffs(context, request, index):
    identity = context.character.id
    holder_index = next((i for i, m in enumerate(request.party) if m.character.id == identity), None)
    if holder_index is None or index != holder_index:
        return []
    elements = {member.character.element for member in request.party}
    if len(elements) < MIN_ELEMENTS:
        observe(
            SOURCE, 'em_boost', owner_id=identity,
            reason='fewer_than_three_elements', element_count=len(elements),
        )
        return []
    meta, _, _, (em_bonus,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', elemental_mastery=em_bonus),
        SOURCE, 'em_boost', owner_id=identity,
    )]


class BalladOfTheFjords(EquipmentEffect):
    def party_buffs(self, context, request, index):
        return party_em_buffs(context, request, index)
