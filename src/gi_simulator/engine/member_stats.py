"""Party context adapter for the shared combat-stat resolver."""
from .stats import resolve_combat_stats


def resolve_member_snapshot(request, index, *, damage_type=None, element=None, extra_buffs=()):
    from .snapshots import member_inputs
    member = request.party[index]
    buffs, equipment_state, off_field, snapshotted = member_inputs(request, index)
    return resolve_combat_stats(
        member.character, [*buffs, *extra_buffs],
        weapon=member.weapon, artifacts=member.artifacts, off_field=off_field,
        equipment_state=equipment_state, damage_type=damage_type, element=element,
        equipment_snapshot=snapshotted)


def collect_member_buffs(request, index):
    return list(resolve_member_snapshot(request, index).buffs)


def resolve_member_stats(request, index):
    return resolve_member_snapshot(request, index).stats
