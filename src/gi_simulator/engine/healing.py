"""Healing has its own modifiers and never goes through damage multipliers."""
from gi_simulator.models.healing import HealingRequest, HealingResult
from .stats import resolve_stats, sum_buffs
from gi_simulator.artifacts import artifact_buffs


def calculate_healing(request: HealingRequest) -> HealingResult:
    caster = resolve_stats(request.caster, sum_buffs([
        *request.caster_buffs, *artifact_buffs(request.caster_artifacts, request.caster),
    ]), weapon=request.caster_weapon, off_field=request.caster_off_field)
    target = resolve_stats(request.target, sum_buffs([
        *request.target_buffs, *artifact_buffs(request.target_artifacts, request.target),
    ]), weapon=request.target_weapon, off_field=request.target_off_field)
    healing = request.healing
    scaling = caster[healing.scaling_stat.value]
    bonus = caster['healing_bonus']
    incoming = target['incoming_healing_bonus']
    amount = (scaling * healing.multiplier + healing.flat) * max(0, 1 + bonus + incoming)
    return HealingResult(
        name=healing.name, amount=amount, scaling_stat_value=scaling,
        multiplier=healing.multiplier, flat=healing.flat,
        healing_bonus=bonus, incoming_healing_bonus=incoming,
    )
