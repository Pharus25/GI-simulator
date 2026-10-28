"""Shared party-member modifiers and stats for panel and healing reads.

Damage reads additionally require hit-specific modifiers and enemy effects.
"""
from gi_simulator.equipment import collect_buffs
from .effects import active_buffs
from .stats import resolve_stats, sum_buffs


def collect_member_buffs(request, index):
    member = request.party[index]
    from gi_simulator.skills import collect_character_buffs
    return [
        *collect_character_buffs(request,index),
        *active_buffs(member.buffs),
        *collect_buffs(
            member.character,
            artifacts=member.artifacts,
            weapon=member.weapon,
            off_field=index != request.active_index,
            equipment_state=request.equipment_states.get(member.character.id),
        ),
    ]


def resolve_member_stats(request, index):
    member = request.party[index]
    return resolve_stats(
        member.character,
        sum_buffs(collect_member_buffs(request, index)),
        weapon=member.weapon,
        include_weapon_buffs=False,
    )
