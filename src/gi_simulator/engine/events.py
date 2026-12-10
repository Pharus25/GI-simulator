"""Ordered external combat events, independent of a skill cast or the clock."""
from gi_simulator.engine.action_log import event_log, explained, emit_trace, trace_scope
from pydantic import TypeAdapter
from gi_simulator.models.actions import ActionEffects, ActionResult
from gi_simulator.models.events import CombatEvent
from .effects import apply_effects_in_place, apply_equipment_changes
from gi_simulator.skills.runtime import dispatch_party_hook, initialize_party, collect_party_values

_EVENT_ADAPTER = TypeAdapter(CombatEvent)


def dispatch_events(request, events, effects):
    from gi_simulator.equipment.runtime import on_event
    for event in events:
        event = _EVENT_ADAPTER.validate_python(event)
        if event.source_id not in {m.character.id for m in request.party}:
            raise ValueError('Combat event source must belong to the party')
        emit_trace('combat_event', str(event.source_id), event=event.model_dump(mode='json'))
        first = len(effects.applied_effects)
        with trace_scope(phase='on_event', hit_index=None):
            dispatch_party_hook(request, 'on_event', event, effects)
            apply_equipment_changes(request, on_event(request, event), effects)
            from .resonance import reaction_effects
            effects.applied_effects.extend(reaction_effects(request, event))
        if len(effects.applied_effects) > first:
            apply_effects_in_place(request, effects.applied_effects[first:])
    return request


@explained('record_combat_events')
def record_combat_events(request, events):
    """Return a result to carry with apply_action_result; never execute request.action."""
    from .health import sync_health
    request.validate_context()
    updated = request.model_copy(deep=True)
    initialize_party(updated)
    sync_health(updated)
    effects = ActionEffects()
    updated = dispatch_events(updated, events, effects)
    result = ActionResult(character_states=updated.character_states, equipment_states=updated.equipment_states,
        health_states=updated.health_states, applied_effects=effects.applied_effects, state_events=effects.state_events,
        energy_events=effects.energy_events, character_reports=effects.character_reports,
        combat_statuses=collect_party_values(updated, 'statuses'), buff_log=event_log(effects, updated))

    result.validate_sources(updated)
    return result
