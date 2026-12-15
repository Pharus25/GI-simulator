"""Evaluate explicit actions, preserving per-hit state and modifier provenance."""
from gi_simulator.engine.action_log import (
    action_buff_log, damage_buff_line, event_log, explained, emit_trace, trace_scope,
)
from gi_simulator.models.actions import ActionRequest, ActionResult, HitContext
from gi_simulator.models.damage import SimulationRequest
from gi_simulator.models.enums import Reaction
from gi_simulator.models.healing import HealingRequest, TargetHealingResult
from .damage import calculate_damage
from .effects import active_buffs, apply_effects_in_place, apply_equipment_changes
from .healing import calculate_healing


@explained('calculate_action')
def calculate_action(request: ActionRequest, *, print_buffs: bool = False) -> ActionResult:
    from gi_simulator.skills import resolve_action, apply_party_talent_bonus
    from gi_simulator.equipment import on_cast, after_healing

    request.validate_context()
    request = request.model_copy(deep=True)
    if request.hit_contexts is not None:
        request.hit = any(context.hit for context in request.hit_contexts)
    from gi_simulator.skills.runtime import (initialize_party, collect_party_values,
        observe_party)
    from .health import sync_health, settle_health
    if request.followup is not None:
        emit_trace('followup_executed', str(request.followup.source_id),
                   reason=request.followup.reason, followup_phase=request.followup.phase,
                   skill=request.followup.skill.name)
    emit_trace('state_available', status='info', character_ids=list(request.character_states),
               equipment_ids=list(request.equipment_states), health_ids=list(request.health_states))
    _phase_call('initialize_party', initialize_party, request)
    sync_health(request)
    health_events = []
    _phase_call('talent_bonus', apply_party_talent_bonus, request)
    effects = _phase_call('resolve_action', resolve_action, request)
    if effects.immediate_effects:
        apply_effects_in_place(request, effects.immediate_effects)
    cast_effects = _phase_call('on_cast', on_cast, request)
    apply_equipment_changes(request, cast_effects, effects)
    # Cast-time equipment effects apply before this action's hits, as in timed battles.
    if cast_effects.applied_effects:
        apply_effects_in_place(request, cast_effects.applied_effects)
    caster = request.party[request.caster_index]
    contexts = request.hit_contexts
    if contexts is not None and len(contexts) != len(effects.damages):
        raise ValueError('hit_contexts must have exactly one entry per primary damage component')
    if contexts is None:
        contexts = [HitContext(hit=request.hit) for _ in effects.damages]
    _dispatch_hook(request, 'validate_action', contexts)
    damages, damage_logs, caster = _resolve_damage_phase(request, effects, contexts, health_events)
    _dispatch_hook(request, 'after_damage_phase', effects)
    with trace_scope(phase='healing'):
        healings, healing_traces, health_changes, healing_phase = _resolve_healing_phase(request, effects, caster)
    buff_log = action_buff_log(request, effects, healings, damage_logs=damage_logs, healing_traces=healing_traces)
    health_events.extend(_settle_healing_phase(request, effects, healings, health_changes, healing_phase, caster))
    from .events import dispatch_events
    # Caller-supplied events first, then notifications emitted by this action's rules.
    request = dispatch_events(request, [*request.combat_events, *effects.emitted_events], effects)
    sync_health(request)
    _finalize_action(request, effects)
    effects.combat_statuses = collect_party_values(request, 'statuses')
    from .snapshots import attach_periodic_snapshots
    attach_periodic_snapshots(request, effects.periodic_effects)
    buff_log.extend(event_log(effects, request))
    result = ActionResult(
        health_states=request.health_states, health_events=health_events,
        buff_log=buff_log,
        character_reports=effects.character_reports, damages=damages, healings=healings,
        applied_effects=effects.applied_effects,
        periodic_effects=effects.periodic_effects,
        character_states=request.character_states, equipment_states=request.equipment_states,
        state_events=effects.state_events, followups=effects.followups,
        energy_events=effects.energy_events,
        combat_statuses=effects.combat_statuses,
        incoming_damage_multiplier=effects.incoming_damage_multiplier,
        incoming_damage_after_reduction=(request.incoming_damage * effects.incoming_damage_multiplier
                                         if request.incoming_damage is not None else None),
    )
    for followup in result.followups:
        emit_trace('followup_pending', str(followup.source_id), reason=followup.reason,
                   followup_phase=followup.phase, skill=followup.skill.name)
    result.validate_sources(request)
    if print_buffs:
        print(f'\n[{caster.character.name}] 本次 action 生效的 buff：')
        for line in result.buff_log or ['无伤害或治疗结算']:
            print(f'  {line}')
    return result


def _resolve_damage_phase(request, effects, contexts, health_events, *, indices=None, on_prepared=None, on_reacted=None,
                          on_resolved=None):
    """``on_reacted(index, resolution, context)`` 在施法者侧输入（属性、命中级增益）取定之后、读取敌人减抗减防并计算伤害
    之前调用，供按帧战斗提交附着并发布反应事件（gcsim ``enemy.attack``：快照与攻击修正在前，``React`` 触发的
    OnSwirl 等事件随后，``calc`` 读取抗性在最后）；返回真值表示其间可能改变了减抗减防，施法者侧的这两类字段改按此刻实时读取。"""
    from gi_simulator.skills.runtime import observe_party, HitResolution
    from gi_simulator.skills import collect_character_buffs
    from gi_simulator.equipment import after_damage
    caster = request.party[request.caster_index]
    damages, damage_logs = [], []
    for index, (skill, context) in enumerate(zip(effects.damages, contexts, strict=True)):
        if indices is not None and index not in indices:
            continue
        with trace_scope(phase='damage', hit_index=index):
            if not context.hit:
                emit_trace('hit_skipped', str(caster.character.id), status='skipped', reason='hit context confirms no hit')
                continue
            resolution = HitResolution(skill, reaction=request.reaction)
            _before_hit(request, resolution, context, effects)
            if on_prepared is not None:
                on_prepared(index, resolution, context)
            from gi_simulator.equipment.runtime import collect_hit_buffs, collect_party_hit_modifiers
            resolution.buffs.extend(collect_hit_buffs(request, resolution.skill, context))
            from .resonance import cryo_buffs, shielded_buffs
            resolution.buffs.extend(cryo_buffs(request, context.enemy_auras))
            resolution.buffs.extend(shielded_buffs(request))
            skill = resolution.skill
            if skill.reaction_damage is None:
                for modifier in collect_party_hit_modifiers(request, skill, context):
                    resolution.additive_base_damage += modifier.additive_base_damage
                    resolution.modifier_usages.extend(modifier.usages)
                    apply_equipment_changes(request, modifier.effects, effects)
            buff_trace = []
            if skill.reaction_damage is not None:
                if on_reacted is not None:
                    on_reacted(index, resolution, context)
                from .reaction_runtime import build_reaction_request, prepare_reaction_damage, observe_reaction_damage
                from gi_simulator.skills import resolve_damage_skill
                direct_skill = resolve_damage_skill(skill, caster.character, caster.constellation)
                if resolution.talent_multiplier != 1:
                    # Talent multipliers scale the direct reaction's skill-based base damage too.
                    direct_skill = direct_skill.model_copy(update={
                        'multiplier': direct_skill.multiplier * resolution.talent_multiplier})
                direct = build_reaction_request(request, direct_skill.reaction_damage, direct_skill.element,
                    {caster.character.id}, origin='direct', skill=direct_skill,
                    coefficient=resolution.reaction_coefficient, extra_buffs=resolution.buffs)
                prepared = prepare_reaction_damage(request, direct)
                damage = prepared.result
                prepared.commit(request, effects)
                if on_resolved is not None:
                    on_resolved(index, skill, damage, context)
                damages.append(damage)
                damage_logs.append(damage_buff_line(skill, damage, index, None, []))
                observe_reaction_damage(request, caster.character.id, damage, effects)
                _dispatch_hook(request, 'after_direct_hit', resolution, context, effects, health_events)
                continue
            from .snapshots import member_inputs, refresh_target_fields
            caster_buffs, caster_state, caster_off_field, snapshotted = member_inputs(request, request.caster_index)
            reacted = False
            if on_reacted is not None:
                if caster_state is not None:
                    caster_state = caster_state.model_copy(deep=True)
                reacted = on_reacted(index, resolution, context)
                if reacted:
                    if snapshotted:
                        caster_buffs = member_inputs(request, request.caster_index)[0]
                    else:
                        caster_buffs = refresh_target_fields(request, request.caster_index, caster_buffs)
            damage_buffs = [*caster_buffs, *active_buffs(request.enemy_buffs)]
            reaction_mastery, live_state, live_off_field = None, None, None
            if snapshotted:
                live_state = request.equipment_states.get(caster.character.id)
                live_off_field = request.caster_index != request.active_index
            if (snapshotted or reacted) and resolution.reaction in (Reaction.AGGRAVATE, Reaction.SPREAD):
                # 激化加算按施法者实时的元素精通结算（gcsim ``em isn't snapshot``）：锁面板的命中不用冻结的精通；
                # gcsim 先发 OnAggravate / OnSpread 再读精通，所以本次反应事件给的精通（如罗网勾针、饰金之梦）也计入。
                from .member_stats import resolve_member_stats
                live = request.model_copy(update={'stat_snapshot': None})
                reaction_mastery = resolve_member_stats(live, request.caster_index)['elemental_mastery']
            damage = calculate_damage(SimulationRequest(
                modifier_usages=[*effects.damage_modifier_usages, *resolution.modifier_usages],
                character=caster.character, skill=skill, buffs=[*damage_buffs, *resolution.buffs],
                constellation=caster.constellation,
                additive_base_damage=resolution.additive_base_damage,
                resource_multiplier=effects.resource_multiplier, talent_multiplier=resolution.talent_multiplier,
                artifacts=caster.artifacts, equipment_state=caster_state,
                weapon=caster.weapon, off_field=caster_off_field, equipment_snapshot=snapshotted,
                enemy=request.enemy, reaction=resolution.reaction, reaction_mastery=reaction_mastery,
                live_equipment_state=live_state, live_off_field=live_off_field,
            ), buff_trace=buff_trace)
            if on_resolved is not None:
                on_resolved(index, skill, damage, context)
            damages.append(damage)
            damage_logs.append(damage_buff_line(skill, damage, index, resolution.reaction, buff_trace))
            from gi_simulator.models.events import DamageResolvedEvent
            observation = DamageResolvedEvent(source_id=caster.character.id,
                active_id=request.party[request.active_index].character.id, hit_index=index,
                critical=context.critical, skill=skill.model_copy(deep=True), result=damage.model_copy(deep=True))
            new_effect_start = len(effects.applied_effects)
            apply_equipment_changes(request, _phase_call('after_damage', after_damage, request, skill, damage, context), effects)
            _dispatch_hook(request, 'after_hit', resolution, context, effects, health_events)
            from gi_simulator.equipment.runtime import party_dispatch
            _phase_call('on_party_damage', observe_party, request, 'on_party_damage', observation, effects)
            apply_equipment_changes(request, _phase_call('on_party_damage', party_dispatch, request, 'on_party_damage', observation), effects)
            if len(effects.applied_effects) > new_effect_start:
                apply_effects_in_place(request, effects.applied_effects[new_effect_start:])
                caster = request.party[request.caster_index]

    return damages, damage_logs, caster


def _resolve_healing_phase(request, effects, caster):
    from gi_simulator.skills.runtime import HealingPhase
    from gi_simulator.skills import collect_character_buffs
    from gi_simulator.models.health import HealthChange
    healings, healing_traces = [], []
    health_changes = []
    healing_phase = HealingPhase()
    _dispatch_hook(request, 'prepare_healing', healing_phase, effects)
    from .snapshots import member_inputs
    caster_buffs, caster_state, caster_off_field, _ = member_inputs(request, request.caster_index)
    for effect in effects.healings:
        targets = range(len(request.party)) if effect.target == 'party' else [
            request.active_index if effect.target == 'active' else
            effect.target_index if effect.target == 'member' else request.caster_index]
        for index in targets:
            target = request.party[index]
            healing = calculate_healing(HealingRequest(
                caster=caster.character, target=target.character, healing=effect.healing, scaling_owner=effect.scaling_owner,
                caster_artifacts=caster.artifacts, target_artifacts=target.artifacts,
                caster_weapon=caster.weapon, target_weapon=target.weapon,
                caster_equipment_state=caster_state,
                target_equipment_state=request.equipment_states.get(target.character.id),
                caster_off_field=caster_off_field,
                target_off_field=index != request.active_index,
                caster_buffs=caster_buffs, target_buffs=[*active_buffs(target.buffs), *collect_character_buffs(request,index)],
            ), trace=healing_traces)
            healing.amount *= effects.healing_multiplier
            _dispatch_hook(request, 'modify_healing', healing_phase, healing, index, effects)
            emit_trace('healing_resolved', str(caster.character.id), target_id=target.character.id,
                       amount=healing.amount, theoretical=True)
            if request.health_states:
                health_changes.append(HealthChange(source_id=caster.character.id,target_id=target.character.id,amount=healing.amount,reason='healing'))
            healings.append(TargetHealingResult(target_index=index, target_id=target.character.id, healing=healing))
    return healings, healing_traces, health_changes, healing_phase


def _dispatch_hook(request, hook, *args):
    from gi_simulator.skills.runtime import dispatch_party_hook
    with trace_scope(phase=hook):
        return dispatch_party_hook(request, hook, *args)


def _finalize_action(request, effects):
    """``finalize_action``, then the caster's equipment factors on the damage this action takes, used by both modes."""
    _dispatch_hook(request, 'finalize_action', effects)
    if request.incoming_damage:
        from gi_simulator.equipment.runtime import incoming_damage_multiplier
        effects.incoming_damage_multiplier *= incoming_damage_multiplier(request)


def _before_hit(request, resolution, context, effects):
    """``before_hit`` with attribution: a character hook that changes the hit's talent multiplier or additive base
    damage without recording a ``BuffUsage`` for it gets a generic one under that character, so the damage log names
    the provider instead of showing an unattributed external input."""
    from gi_simulator.skills.runtime import party_handlers
    from gi_simulator.extensions.registry import character_registration
    from gi_simulator.models.trace import BuffOrigin, BuffUsage
    recipient = request.party[request.caster_index].character.id
    with trace_scope(phase='before_hit'):
        for handler, owner in party_handlers(request, 'before_hit', with_owner=True):
            if handler.before_hit is None:
                continue
            multiplier, addition = resolution.talent_multiplier, resolution.additive_base_damage
            recorded = len(resolution.modifier_usages)
            handler.before_hit(request, resolution, context, effects)
            covered = {key for usage in resolution.modifier_usages[recorded:] for key in usage.values}
            values = {}
            if resolution.talent_multiplier != multiplier and multiplier and 'talent_multiplier' not in covered:
                values['talent_multiplier'] = resolution.talent_multiplier / multiplier
            if resolution.additive_base_damage != addition and 'additive_base_damage' not in covered:
                values['additive_base_damage'] = resolution.additive_base_damage - addition
            for key, value in values.items():
                source = f'character:{character_registration(owner).key}'
                resolution.modifier_usages.append(BuffUsage(
                    name='倍率修正' if key == 'talent_multiplier' else '附加伤害',
                    origin=BuffOrigin(source=source, mechanism_id=f'{source}.before_hit', owner_id=owner),
                    recipient_id=recipient, values={key: value}, category='modifier'))


def _phase_call(phase, function, *args):
    with trace_scope(phase=phase):
        return function(*args)


def _settle_healing_phase(request, effects, healings, health_changes, healing_phase, caster):
    """Shared atomic healing batch and its observers, used by both execution modes."""
    from .health import settle_health, sync_health
    from gi_simulator.equipment import after_healing
    from gi_simulator.skills.runtime import observe_party
    healing_health_events = settle_health(request, health_changes, effects) if health_changes else []
    _dispatch_hook(request, 'after_healing', healing_phase, effects)
    _dispatch_hook(request, 'after_action', effects)
    sync_health(request)
    apply_equipment_changes(request, _phase_call('after_healing', after_healing, request, healings), effects)
    if healings:
        from gi_simulator.models.events import HealingResolvedEvent
        from gi_simulator.equipment.runtime import party_dispatch
        observation = HealingResolvedEvent(source_id=caster.character.id,
            active_id=request.party[request.active_index].character.id,
            healings=[h.model_copy(deep=True) for h in healings],
            health_events=[e.model_copy(deep=True) for e in healing_health_events] if request.health_states else None)
        _phase_call('on_party_healing', observe_party, request, 'on_party_healing', observation, effects)
        apply_equipment_changes(request, _phase_call('on_party_healing', party_dispatch, request, 'on_party_healing', observation), effects)
    return healing_health_events
