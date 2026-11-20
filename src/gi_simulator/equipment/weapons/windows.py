"""Shared helpers for weapons whose state is a few timed windows (no clock)."""
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.engine.action_log import trace_scope
from ..explanation import explain


def update_holder_state(request, source_id, source, key, change, *, label, explanation=None, window=None):
    """Copy ``request``, check the holder equips ``key`` and apply ``change(state)``; return the copy."""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.weapon is None or member.weapon.key != key:
            raise ValueError(f'{label} requires its equipped holder')
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(source)
        change(state)
        explain(source, 'expiry', owner_id=source_id, window=window, state_after=state.model_dump())
        return updated
