"""Batch health settlement, separate from theoretical healing and max-HP sync."""
from gi_simulator.engine.action_log import explained, emit_trace, trace_scope

from gi_simulator.models.health import HealthState, HealthEvent
from gi_simulator.models.actions import ActionEffects
from gi_simulator.catalog.references import normalize_character_mapping


def require_health(request):
    if set(request.health_states) != {m.character.id for m in request.party}:
        raise ValueError("Initialize health for every party member first")


def sync_health(request):
    from .member_stats import resolve_member_stats

    for index, m in enumerate(request.party):
        h = request.health_states.get(m.character.id)
        if h is not None:
            maximum = resolve_member_stats(request, index)["hp"]
            request.health_states[m.character.id] = HealthState(
                current=h.current / h.maximum * maximum, maximum=maximum
            )


@explained('initialize_health')
def initialize_health(request, ratios=None):
    from .member_stats import resolve_member_stats
    from gi_simulator.skills.runtime import initialize_party

    updated = request.model_copy(deep=True)
    initialize_party(updated)
    ratios = normalize_character_mapping({} if ratios is None else ratios)
    if set(ratios) - {m.character.id for m in updated.party}:
        raise ValueError("Unknown health target")
    for index, m in enumerate(updated.party):
        ratio = ratios.get(m.character.id, 1)
        if not 0 <= ratio <= 1:
            raise ValueError("Health ratio must be between zero and one")
        maximum = resolve_member_stats(updated, index)["hp"]
        updated.health_states[m.character.id] = HealthState(current=maximum * ratio, maximum=maximum)
    return updated


def settle_health(request, changes, effects):
    require_health(request)
    sync_health(request)
    events = []
    ids = {m.character.id for m in request.party}
    for change in changes:
        if change.target_id not in ids or change.source_id not in ids:
            raise ValueError("Health source and target must belong to party")
        if (change.reason == "healing" and change.amount < 0) or (
            change.reason != "healing" and change.amount > 0
        ):
            raise ValueError("Invalid health change sign")
        h = request.health_states[change.target_id]
        before = h.current
        after = min(h.maximum, max(0, before + change.amount))
        events.append(
            HealthEvent(
                target_id=change.target_id,
                source_id=change.source_id,
                reason=change.reason,
                before=before,
                after=after,
                maximum=h.maximum,
                theoretical=abs(change.amount),
                effective=abs(after - before),
                overflow=max(0, before + change.amount - h.maximum) if change.reason == "healing" else 0,
            )
        )
        emit_trace('health_changed', str(change.source_id), target_id=change.target_id,
                   reason=change.reason, before=before, after=after,
                   theoretical=abs(change.amount), effective=abs(after - before),
                   overflow=events[-1].overflow)
        h.current = after
    from gi_simulator.skills.runtime import dispatch_party_hook
    with trace_scope(phase='on_health_events', hit_index=None):
        dispatch_party_hook(request, 'on_health_events', events, effects)
    from gi_simulator.equipment.runtime import party_dispatch
    from .effects import apply_equipment_changes
    with trace_scope(phase='on_health_events', hit_index=None):
        apply_equipment_changes(request, party_dispatch(request, 'on_health_events', events), effects)
    sync_health(request)
    return events


@explained('apply_health_changes')
def apply_health_changes(request, changes):
    from gi_simulator.skills.runtime import initialize_party

    updated = request.model_copy(deep=True)
    updated.validate_context()
    initialize_party(updated)
    effects = ActionEffects()
    events = settle_health(updated, changes, effects)
    return updated, events, effects
