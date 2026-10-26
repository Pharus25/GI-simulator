"""Evaluate role-produced effects using the damage and healing calculators."""
from gi_simulator.models.actions import ActionRequest, ActionResult, TargetHealingResult
from gi_simulator.models.damage import SimulationRequest
from gi_simulator.models.healing import HealingRequest
from .damage import calculate_damage
from .effects import active_buffs
from .healing import calculate_healing
from gi_simulator.weapons import healing_weapon_effects


def calculate_action(request: ActionRequest) -> ActionResult:
    from gi_simulator.skills import resolve_action

    request.validate_context()
    effects = resolve_action(request)
    caster = request.party[request.caster_index]
    caster_buffs = active_buffs(caster.buffs)
    # New effects remain in the result until the caller explicitly applies them.
    damage_buffs = [*caster_buffs, *active_buffs(request.enemy_buffs)]
    damages = [calculate_damage(SimulationRequest(
        character=caster.character, skill=skill, buffs=damage_buffs,
        artifacts=caster.artifacts,
        weapon=caster.weapon, off_field=request.caster_index != request.active_index,
        enemy=request.enemy, reaction=request.reaction,
    )) for skill in effects.damages] if request.hit else []

    healings = []
    for effect in effects.healings:
        if effect.target == 'party':
            targets = range(len(request.party))
        else:
            targets = [request.active_index if effect.target == 'active' else request.caster_index]
        for index in targets:
            target = request.party[index]
            healing = calculate_healing(HealingRequest(
                caster=caster.character, target=target.character, healing=effect.healing,
                caster_artifacts=caster.artifacts, target_artifacts=target.artifacts,
                caster_weapon=caster.weapon, target_weapon=target.weapon,
                caster_off_field=request.caster_index != request.active_index,
                target_off_field=index != request.active_index,
                caster_buffs=caster_buffs, target_buffs=active_buffs(target.buffs),
            ))
            healings.append(TargetHealingResult(
                target_index=index, target_id=target.character.id, healing=healing,
            ))
    return ActionResult(
        damages=damages, healings=healings,
        applied_effects=[*effects.applied_effects, *healing_weapon_effects(request, healings)],
        periodic_effects=effects.periodic_effects,
    )
