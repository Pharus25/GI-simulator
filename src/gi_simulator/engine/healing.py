"""Healing has its own modifiers and never goes through damage multipliers."""
from gi_simulator.models.healing import HealingRequest, HealingResult
from .stats import resolve_stats, sum_buffs
from gi_simulator.equipment import collect_buffs


def calculate_healing(request: HealingRequest) -> HealingResult:
    caster = resolve_stats(request.caster, sum_buffs([
        *request.caster_buffs, *collect_buffs(request.caster, artifacts=request.caster_artifacts,
            weapon=request.caster_weapon, off_field=request.caster_off_field,
            equipment_state=request.caster_equipment_state),
    ]), weapon=request.caster_weapon, include_weapon_buffs=False)
    target = resolve_stats(request.target, sum_buffs([
        *request.target_buffs, *collect_buffs(request.target, artifacts=request.target_artifacts,
            weapon=request.target_weapon, off_field=request.target_off_field,
            equipment_state=request.target_equipment_state),
    ]), weapon=request.target_weapon, include_weapon_buffs=False)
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
