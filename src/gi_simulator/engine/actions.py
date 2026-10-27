"""Evaluate role-produced effects using the damage and healing calculators."""
from gi_simulator.models.actions import ActionRequest, ActionResult, TargetHealingResult
from gi_simulator.models.damage import SimulationRequest
from gi_simulator.models.healing import HealingRequest
from .damage import calculate_damage
from .effects import active_buffs, apply_effects
from .healing import calculate_healing
from gi_simulator.weapons import healing_weapon_effects


def calculate_action(request: ActionRequest, *, print_buffs: bool = False) -> ActionResult:
    from gi_simulator.skills import resolve_action, constellation_additive_damage

    request.validate_context()
    effects = resolve_action(request)
    # Cast-time C1 applies to this action; hit-time debuffs remain deferred.
    if effects.immediate_effects:
        request = apply_effects(request, effects.immediate_effects)
    caster = request.party[request.caster_index]
    caster_buffs = active_buffs(caster.buffs)
    # Hit-time effects apply only after the caller explicitly carries them forward.
    damage_buffs = [*caster_buffs, *active_buffs(request.enemy_buffs)]
    damages = [calculate_damage(SimulationRequest(
        character=caster.character, skill=skill, buffs=damage_buffs,
        constellation=caster.constellation,
        additive_base_damage=constellation_additive_damage(request, skill, effects.constellations),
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
            healing.amount *= effects.healing_multiplier
            healings.append(TargetHealingResult(
                target_index=index, target_id=target.character.id, healing=healing,
            ))
    from .action_log import action_buff_log

    result = ActionResult(
        buff_log=action_buff_log(request, effects, healings),
        constellations=effects.constellations,
        damages=damages, healings=healings,
        applied_effects=[*effects.applied_effects, *healing_weapon_effects(request, healings)],
        periodic_effects=effects.periodic_effects,
    )
    if print_buffs:
        print(f'[{caster.character.name}] 本次 action 生效的 buff：')
        for line in result.buff_log or ['无伤害或治疗结算']:
            print(f'  {line}')
    return result
