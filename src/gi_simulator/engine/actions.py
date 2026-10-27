"""Evaluate explicit actions, preserving per-hit state and modifier provenance."""
from gi_simulator.models.actions import ActionRequest, ActionResult, TargetHealingResult, SkillAction
from gi_simulator.models.combat_state import HitContext
from gi_simulator.models.damage import SimulationRequest
from gi_simulator.models.healing import HealingRequest
from .damage import calculate_damage
from .effects import active_buffs, apply_effects, apply_equipment_changes
from .healing import calculate_healing


def calculate_action(request: ActionRequest, *, print_buffs: bool = False) -> ActionResult:
    from gi_simulator.skills import resolve_action, constellation_additive_damage, apply_party_talent_bonus
    from gi_simulator.skills import skirk_state
    from gi_simulator.equipment import on_cast, after_damage, after_healing
    from .action_log import action_buff_log, damage_buff_line

    request.validate_context()
    request = request.model_copy(deep=True)
    if request.hit_contexts is not None:
        request.hit = any(context.hit for context in request.hit_contexts)
    skirk_state.initialize(request)
    apply_party_talent_bonus(request)
    effects = resolve_action(request)
    if effects.immediate_effects:
        request = apply_effects(request, effects.immediate_effects)
    apply_equipment_changes(request, on_cast(request), effects)
    caster = request.party[request.caster_index]
    caster_buffs = active_buffs(caster.buffs)
    damage_buffs = [*caster_buffs, *active_buffs(request.enemy_buffs)]
    contexts = request.hit_contexts
    if contexts is not None and len(contexts) != len(effects.damages):
        raise ValueError('hit_contexts must have exactly one entry per primary damage component')
    if contexts is None:
        contexts = [HitContext(hit=request.hit) for _ in effects.damages]
    # A pending C6 between primary hits can spend Wither charges. Without a clock,
    # require explicit single-hit actions instead of silently choosing an order.
    state = request.character_states.get(skirk_state.ID)
    if (isinstance(request.action, SkillAction) and request.action.character_key == 'skirk'
            and request.action.key == 'flash_normal_attack_3' and state is not None
            and state.wither_remaining and state.c6_stacks
            and any(c.hit and c.c6_ready for c in contexts[:-1])):
        raise ValueError('Use single-hit actions to interleave C6 follow-ups and Wither consumption')
    damages, damage_logs = [], []
    for index, (skill, context) in enumerate(zip(effects.damages, contexts, strict=True)):
        if not context.hit:
            continue
        bonuses, talent_multiplier = skirk_state.before_hit(request, skill, context, effects)
        buff_trace = []
        damage = calculate_damage(SimulationRequest(
            character=caster.character, skill=skill, buffs=[*damage_buffs, *bonuses],
            constellation=caster.constellation,
            additive_base_damage=constellation_additive_damage(request, skill, effects.constellations),
            resource_multiplier=effects.resource_multiplier, talent_multiplier=talent_multiplier,
            artifacts=caster.artifacts, equipment_state=request.equipment_states.get(caster.character.id),
            weapon=caster.weapon, off_field=request.caster_index != request.active_index,
            enemy=request.enemy, reaction=request.reaction,
        ), buff_trace=buff_trace)
        damages.append(damage)
        damage_logs.append(damage_buff_line(skill, damage, index, request.reaction, buff_trace))
        apply_equipment_changes(request, after_damage(request, skill, damage), effects)
        skirk_state.after_hit(request, skill, context, effects)

    if request.rift_created and not (isinstance(request.action, SkillAction) and request.action.key == 'record_rift'):
        skirk_state.create_rift(request, effects)
    healings = []
    for effect in effects.healings:
        targets = range(len(request.party)) if effect.target == 'party' else [
            request.active_index if effect.target == 'active' else request.caster_index]
        for index in targets:
            target = request.party[index]
            healing = calculate_healing(HealingRequest(
                caster=caster.character, target=target.character, healing=effect.healing,
                caster_artifacts=caster.artifacts, target_artifacts=target.artifacts,
                caster_weapon=caster.weapon, target_weapon=target.weapon,
                caster_equipment_state=request.equipment_states.get(caster.character.id),
                target_equipment_state=request.equipment_states.get(target.character.id),
                caster_off_field=request.caster_index != request.active_index,
                target_off_field=index != request.active_index,
                caster_buffs=caster_buffs, target_buffs=active_buffs(target.buffs),
            ))
            healing.amount *= effects.healing_multiplier
            healings.append(TargetHealingResult(target_index=index, target_id=target.character.id, healing=healing))
    buff_log = action_buff_log(request, effects, healings, damage_logs=damage_logs)
    apply_equipment_changes(request, after_healing(request, healings), effects)
    result = ActionResult(
        buff_log=buff_log,
        constellations=effects.constellations, damages=damages, healings=healings,
        applied_effects=effects.applied_effects,
        periodic_effects=effects.periodic_effects,
        character_states=request.character_states, equipment_states=request.equipment_states,
        state_events=effects.state_events, followups=effects.followups,
        incoming_damage_multiplier=effects.incoming_damage_multiplier,
        incoming_damage_after_reduction=(request.incoming_damage * effects.incoming_damage_multiplier
                                         if request.incoming_damage is not None else None),
    )
    if print_buffs:
        print(f'[{caster.character.name}] 本次 action 生效的 buff：')
        for line in result.buff_log or ['无伤害或治疗结算']:
            print(f'  {line}')
    return result
