"""Batch health settlement, separate from theoretical healing and max-HP sync."""

from gi_simulator.models.health import HealthState, HealthEvent
from gi_simulator.models.actions import ActionEffects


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


def initialize_health(request, ratios=None):
    from .member_stats import resolve_member_stats
    from gi_simulator.skills.furina.state import initialize

    updated = request.model_copy(deep=True)
    initialize(updated)
    from gi_simulator.skills.vodyanitsa.state import initialize as initialize_vodyanitsa
    initialize_vodyanitsa(updated)
    ratios = ratios or {}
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
        h.current = after
    from gi_simulator.skills.furina.state import on_health_events

    on_health_events(request, events, effects)
    from gi_simulator.equipment.registry import WEAPON_EFFECTS

    for index, m in enumerate(request.party):
        if m.weapon is not None:
            WEAPON_EFFECTS[m.weapon.key].on_health_events(request, index, events, effects)
    sync_health(request)
    return events


def apply_health_changes(request, changes):
    from gi_simulator.skills.furina.state import initialize

    updated = request.model_copy(deep=True)
    updated.validate_context()
    initialize(updated)
    effects = ActionEffects()
    events = settle_health(updated, changes, effects)
    return updated, events, effects
