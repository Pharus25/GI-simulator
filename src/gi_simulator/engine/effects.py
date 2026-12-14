"""Explicit application and refresh of effects, without a clock or input mutation."""
from gi_simulator.engine.action_log import (
    explained, emit_trace, trace_scope, copy_buff_source, buff_source, register_buff_source,
)
from collections.abc import Iterable

from gi_simulator.models.actions import ActionRequest, AppliedEffect
from gi_simulator.models.buffs import Buff


def active_buffs(entries: Iterable[Buff | AppliedEffect]) -> list[Buff]:
    """Preserve plain modifiers; the last wrapped effect with the same identity wins."""
    plain = []
    effects = {}
    for entry in entries:
        if isinstance(entry, AppliedEffect):
            if entry.origin is not None:
                register_buff_source(entry.buff, entry.origin.source, entry.origin.mechanism_id,
                                     owner_id=entry.origin.owner_id)
            else:
                register_buff_source(entry.buff, 'external', owner_id=entry.source_id)
            previous = effects.get(entry.identity)
            if previous is not None:
                emit_trace('buff_filtered', buff_source(previous.buff)[0], status='skipped',
                           reason='同来源效果由后一个实例刷新', effect_id=previous.effect_id)
            effects[entry.identity] = entry
        else:
            plain.append(entry)
    grouped = {}
    ordinary = []
    for entry in effects.values():
        if entry.exclusive_group is None:
            ordinary.append(entry.buff)
        else:
            group = (entry.exclusive_group, entry.target, entry.target_index)
            if group not in grouped or entry.strength >= grouped[group].strength:
                if group in grouped:
                    emit_trace('buff_filtered', buff_source(grouped[group].buff)[0], status='skipped',
                               reason='同互斥组采用较强或较新的效果', exclusive_group=entry.exclusive_group)
                grouped[group] = entry
            else:
                emit_trace('buff_filtered', buff_source(entry.buff)[0], status='skipped',
                           reason='同互斥组已有更强效果', exclusive_group=entry.exclusive_group)
    return [*plain, *ordinary, *(entry.buff for entry in grouped.values())]


@explained('apply_effects')
def apply_effects(request: ActionRequest, effects: Iterable[AppliedEffect]) -> ActionRequest:
    """Return an independent request with effects routed and refreshed explicitly.

    Durations are metadata: remove expired effects yourself before the next calculation.
    """
    request.validate_context()
    updated = request.model_copy(deep=True)
    from gi_simulator.models.registered import normalize_extensions
    normalize_extensions(updated)
    apply_effects_in_place(updated, effects)
    return updated


def apply_effects_in_place(request: ActionRequest, effects: Iterable[AppliedEffect]) -> None:
    """Route effects on a normalized engine-owned request, preserving hit order."""
    identities = {member.character.id for member in request.party}
    for original in effects:
        effect = original.model_copy(deep=True)
        copy_buff_source(original.buff, effect.buff)
        effect.validate_target()
        if effect.source_id not in identities:
            raise ValueError('Effect source must belong to the party')
        if effect.target == 'enemy':
            entries = request.enemy_buffs
        else:
            if effect.target_index is None or effect.target_index >= len(request.party):
                raise ValueError('Effect target must belong to the party')
            entries = request.party[effect.target_index].buffs
        entries[:] = [entry for entry in entries
                      if not isinstance(entry, AppliedEffect) or entry.identity != effect.identity]
        copied = effect
        if effect.origin is not None:
            register_buff_source(copied.buff, effect.origin.source, effect.origin.mechanism_id,
                                 owner_id=effect.source_id)
        entries.append(copied)
        emit_trace('effect_applied', buff_source(copied.buff)[0],
                   mechanism_id=buff_source(copied.buff)[1], owner_id=effect.source_id, effect_id=effect.effect_id,
                   target=effect.target, target_index=effect.target_index,
                   buff=effect.buff.model_dump(mode='json'))
    request.validate_context()


@explained('apply_action_result')
def apply_action_result(request: ActionRequest, result) -> ActionRequest:
    """Carry an action's effects and states forward. Never executes pending follow-ups."""
    result.validate_sources(request)
    updated = apply_effects(request, result.applied_effects)
    updated.health_states = {key: state.model_copy(deep=True) for key, state in result.health_states.items()}
    updated.character_inputs = {}
    updated.equipment_inputs = {}
    updated.character_states = {key: state.model_copy(deep=True) for key, state in result.character_states.items()}
    updated.equipment_states = {key: state.model_copy(deep=True) for key, state in result.equipment_states.items()}
    emit_trace('state_carried', character_ids=list(updated.character_states),
               equipment_ids=list(updated.equipment_states), health_ids=list(updated.health_states))
    for followup in result.followups:
        emit_trace('followup_pending', str(followup.source_id), reason=followup.reason,
                   followup_phase=followup.phase, skill=followup.skill.name)
    # Per-action input is not a persistent trigger.
    updated.hit_contexts = None
    updated.incoming_damage = None
    updated.cast_type = None
    updated.followup = None
    updated.combat_events = []
    updated.stat_snapshot = None
    return updated


@explained('make_followup_request')
def make_followup_request(request: ActionRequest, followup, *, hit_context=None) -> ActionRequest:
    """Build the next follow-up from the caller's latest carried state.

    Call after apply_action_result, and carry each follow-up before the next one.
    The C2 override only preserves the pre-new-effect phase; stats remain dynamic.
    """
    updated = request.model_copy(deep=True)
    index = next((i for i, member in enumerate(updated.party) if member.character.id == followup.source_id), None)
    if index is None:
        raise ValueError('Follow-up source must belong to the party')
    # Assign together: assignment validation must not see an old caster/action pair.
    updated = updated.model_copy(update={
        'action': followup.skill.model_copy(deep=True), 'caster_index': index,
        'followup': followup.model_copy(deep=True), 'cast_type': None,
        'hit_contexts': [hit_context.model_copy(deep=True)] if hit_context is not None else None,
        'hit': True, 'incoming_damage': None,
        'character_inputs': {k: v.model_copy(deep=True) for k, v in followup.character_inputs.items()},
        'equipment_inputs': {},
        'combat_events': [],
    })
    from gi_simulator.models.registered import normalize_extensions
    normalize_extensions(updated)
    updated.validate_context()
    return updated


def apply_equipment_changes(request, equipment_effects, action_effects):
    """Internal reducer: mutate only the engine-owned request and effect accumulator.

    Equipment hooks return typed substates. Changes for different equipment merge
    without replacing the owner's energy or other equipment state.
    """
    from gi_simulator.equipment.models import EquipmentState
    from gi_simulator.models.registered import validate_payload, require_equipped
    from gi_simulator.extensions.registry import equipment_registration
    ids = {m.character.id for m in request.party}
    for change in equipment_effects.state_changes:
        if change.source_id not in ids:
            raise ValueError('Equipment state source must belong to the party')
        require_equipped(request, change.source_id, change.key)
        registration = equipment_registration(change.key)
        state = request.equipment_states.setdefault(change.source_id, EquipmentState())
        state.effects[change.key] = validate_payload(registration, 'state_model', change.state)
    for change in equipment_effects.input_changes:
        if change.source_id not in ids:
            raise ValueError('Equipment input source must belong to the party')
        require_equipped(request, change.source_id, change.key)
        registration = equipment_registration(change.key)
        request.equipment_inputs.setdefault(change.source_id, {})[change.key] = validate_payload(
            registration, 'input_model', change.value)
    action_effects.state_events.extend(equipment_effects.state_events)
    action_effects.applied_effects.extend(equipment_effects.applied_effects)
    action_effects.energy_events.extend(equipment_effects.energy_events)
    action_effects.emitted_events.extend(equipment_effects.emitted_events)
    if equipment_effects.health_changes:
        if request.health_states:
            from .health import settle_health
            settle_health(request, equipment_effects.health_changes, action_effects)
        else:
            from .action_log import emit_trace
            emit_trace('health_skipped', 'equipment', status='skipped', reason='health not initialized')


def switch_active_member_in_place(request: ActionRequest, active_index: int):
    """Switch the engine-owned request; caller applies and schedules returned effects."""
    from gi_simulator.equipment import on_switch
    from gi_simulator.models.actions import ActionEffects
    from gi_simulator.skills.runtime import dispatch_party_hook
    with trace_scope(phase='on_switch', hit_index=None):
        changes = on_switch(request, active_index)
    with trace_scope(phase='validate_switch', hit_index=None):
        dispatch_party_hook(request, 'validate_switch', active_index)
    request.active_index = active_index
    effects = ActionEffects()
    apply_equipment_changes(request, changes, effects)
    return effects


@explained('switch_active_member')
def switch_active_member(request: ActionRequest, active_index: int):
    """Return (independent request, state events) for an explicit switch; advance no time.

    Re-selecting the active member does not refresh effects. Callers must end
    character stances that prohibit switching before using this helper.
    """
    updated = request.model_copy(deep=True)
    from gi_simulator.models.registered import normalize_extensions
    normalize_extensions(updated)
    effects = switch_active_member_in_place(updated, active_index)
    apply_effects_in_place(updated, effects.applied_effects)
    emit_trace('active_member_switched' if active_index != request.active_index else 'active_member_unchanged', str(updated.party[active_index].character.id),
               previous_index=request.active_index, active_index=active_index)
    return updated, effects.state_events
