"""Party context adapter for the shared combat-stat resolver."""
from .stats import resolve_combat_stats


def resolve_member_snapshot(request, index, *, damage_type=None, element=None, extra_buffs=()):
    from gi_simulator.skills import collect_character_buffs
    member = request.party[index]
    return resolve_combat_stats(
        member.character, [*collect_character_buffs(request, index), *member.buffs, *extra_buffs],
        weapon=member.weapon, artifacts=member.artifacts,
        off_field=index != request.active_index,
        equipment_state=request.equipment_states.get(member.character.id), damage_type=damage_type, element=element)


def collect_member_buffs(request, index):
    return list(resolve_member_snapshot(request, index).buffs)


def resolve_member_stats(request, index):
    return resolve_member_snapshot(request, index).stats
