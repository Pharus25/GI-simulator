"""Ordered external combat events, independent of a skill cast or the clock."""
from pydantic import TypeAdapter
from gi_simulator.models.actions import ActionEffects, ActionResult
from gi_simulator.models.events import CombatEvent
from .effects import apply_effects, apply_equipment_changes


def dispatch_events(request, events, effects):
    from gi_simulator.equipment.runtime import on_event
    from gi_simulator.skills.vodyanitsa import state
    for event in events:
        event = TypeAdapter(CombatEvent).validate_python(event)
        if event.source_id not in {m.character.id for m in request.party}:
            raise ValueError('Combat event source must belong to the party')
        first = len(effects.applied_effects)
        state.on_event(request, event, effects)
        apply_equipment_changes(request, on_event(request, event), effects)
        if len(effects.applied_effects) > first:
            request = apply_effects(request, effects.applied_effects[first:])
    return request


def event_log(effects):
    lines = [f'状态[{e.source_id}] {e.key}: {e.operation}'
             + (f' amount={e.amount:g}' if e.amount is not None else '')
             + (f' duration={e.duration:g}s' if e.duration is not None else '')
             for e in effects.state_events if e.key.startswith(('vodyanitsa.', 'tenacity.', 'favonius.'))]
    lines.extend(f'装备/角色效果[{e.source_id}] {e.buff.name} → {e.target}:{e.target_index}，{e.duration}s'
                 for e in effects.applied_effects if e.exclusive_group or e.effect_id.startswith('vodyanitsa.'))
    lines.extend(f'能量事件[{e.source_id}] {e.reason}: {e.kind}={e.amount:g}' for e in effects.energy_events)
    lines.extend(f'星扩散[{e.source_id}] 外部基础={e.base_damage:g} 附加基础={e.additive_base_damage:g}'
                 f' 暴伤增量={e.crit_damage_bonus:.0%} 擢升={e.elevation:.0%}' for e in effects.stellar_modifiers)
    return lines


def record_combat_events(request, events):
    """Return a result to carry with apply_action_result; never execute request.action."""
    from gi_simulator.skills.vodyanitsa import state
    from gi_simulator.skills.furina.state import initialize as initialize_furina
    from .health import sync_health
    request.validate_context()
    updated = request.model_copy(deep=True)
    state.initialize(updated)
    initialize_furina(updated)
    sync_health(updated)
    effects = ActionEffects()
    updated = dispatch_events(updated, events, effects)
    return ActionResult(character_states=updated.character_states, equipment_states=updated.equipment_states,
        health_states=updated.health_states, applied_effects=effects.applied_effects, state_events=effects.state_events,
        energy_events=effects.energy_events, stellar_modifiers=effects.stellar_modifiers,
        combat_statuses=state.statuses(updated), buff_log=event_log(effects))
