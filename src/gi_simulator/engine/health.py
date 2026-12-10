"""Batch health settlement, separate from theoretical healing and max-HP sync."""
from gi_simulator.engine.action_log import explained, emit_trace, trace_scope

from gi_simulator.models.health import BOND_CAP_RATIO, HealthState, HealthEvent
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
                current=h.current / h.maximum * maximum, maximum=maximum,
                bond=min(h.bond, maximum * BOND_CAP_RATIO),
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
        if change.reason != "bond" and ((change.reason == "healing" and change.amount < 0) or (
            change.reason != "healing" and change.amount > 0
        )):
            raise ValueError("Invalid health change sign")
        h = request.health_states[change.target_id]
        before, bond_before = h.current, h.bond
        if change.reason == "bond":
            # 赋予（正）或消耗（负）生命之契，至多为生命值上限的 200%；不改变生命值。
            bond_after = min(h.maximum * BOND_CAP_RATIO, max(0, bond_before + change.amount))
            after, healed = before, 0
        elif change.reason == "healing":
            # 治疗先抵消生命之契；生命之契按完整治疗量减少（gcsim 同）。
            healed = max(0, change.amount - bond_before)
            bond_after = max(0, bond_before - change.amount)
            after = min(h.maximum, before + healed)
        else:
            healed, bond_after = change.amount, bond_before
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
                effective=abs(after - before) if change.reason != "bond" else abs(bond_after - bond_before),
                overflow=max(0, before + healed - h.maximum) if change.reason == "healing" else 0,
                bond_before=bond_before,
                bond_after=bond_after,
            )
        )
        emit_trace('health_changed', str(change.source_id), target_id=change.target_id,
                   reason=change.reason, before=before, after=after,
                   theoretical=abs(change.amount), effective=events[-1].effective,
                   overflow=events[-1].overflow, bond_before=bond_before, bond_after=bond_after)
        h.current, h.bond = after, bond_after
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
