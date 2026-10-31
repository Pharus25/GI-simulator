"""Healing has its own modifiers and never goes through damage multipliers."""
from dataclasses import dataclass

from gi_simulator.models.healing import HealingRequest, HealingResult
from .stats import ResolvedStats, resolve_combat_stats


@dataclass(frozen=True)
class HealingTrace:
    caster: ResolvedStats
    target: ResolvedStats


def calculate_healing(request: HealingRequest, *, trace: list[HealingTrace] | None = None) -> HealingResult:
    caster_snapshot = resolve_combat_stats(request.caster, request.caster_buffs,
        artifacts=request.caster_artifacts, weapon=request.caster_weapon,
        off_field=request.caster_off_field, equipment_state=request.caster_equipment_state)
    target_snapshot = resolve_combat_stats(request.target, request.target_buffs,
        artifacts=request.target_artifacts, weapon=request.target_weapon,
        off_field=request.target_off_field, equipment_state=request.target_equipment_state)
    if trace is not None:
        trace.append(HealingTrace(caster_snapshot, target_snapshot))
    caster, target = caster_snapshot.stats, target_snapshot.stats
    healing = request.healing
    scaling = (caster if request.scaling_owner == 'caster' else target)[healing.scaling_stat.value]
    bonus = caster['healing_bonus']
    incoming = target['incoming_healing_bonus']
    amount = (scaling * healing.multiplier + healing.flat) * max(0, 1 + bonus + incoming)
    return HealingResult(
        name=healing.name, amount=amount, scaling_stat_value=scaling,
        multiplier=healing.multiplier, flat=healing.flat,
        healing_bonus=bonus, incoming_healing_bonus=incoming,
    )
