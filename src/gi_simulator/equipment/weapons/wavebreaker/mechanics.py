"""驭浪的海祇民系列：按队伍元素能量上限总和提升装备者元素爆发伤害；只读查询。"""
from gi_simulator.models import Buff
from ...explanation import collected, observe
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import PASSIVE_NAME


def member_energy_max(character, source, owner_id):
    """读取角色的元素能量上限；``energy_resource='none'`` 按 0 处理，未注册角色记录观测后按 0 处理。"""
    from gi_simulator.extensions.registry import character_registration
    try:
        registration = character_registration(character.id)
    except ValueError:
        observe(source, 'burst_damage', owner_id=owner_id, reason='energy_max_unknown', target_id=character.id)
        return 0.0
    if registration.energy_resource == 'none':
        return 0.0
    return float(registration.energy_max or 0.0)


def party_burst_buffs(context, request, index):
    source = f'weapon:{context.weapon.key}'
    identity = context.character.id
    holder_index = next((i for i, m in enumerate(request.party) if m.character.id == identity), None)
    if holder_index is None or index != holder_index:
        return []
    total_energy = sum(member_energy_max(member.character, source, identity) for member in request.party)
    meta, _, _, (per_energy, max_bonus) = resolve_weapon_properties(context.weapon)
    bonus = min(max_bonus, total_energy * per_energy)
    if bonus <= 0:
        return []
    return [collected(
        Buff(
            name=f'{meta["name"]}·{PASSIVE_NAME}',
            damage_bonus=bonus,
            damage_types=['burst'],
        ),
        source, 'burst_damage', owner_id=identity,
    )]


class Wavebreaker(EquipmentEffect):
    def party_buffs(self, context, request, index):
        return party_burst_buffs(context, request, index)
