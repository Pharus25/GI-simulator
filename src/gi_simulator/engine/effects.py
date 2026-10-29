"""Explicit application and refresh of effects, without a clock or input mutation."""
from collections.abc import Iterable

from gi_simulator.models.actions import ActionRequest, AppliedEffect
from gi_simulator.models.buffs import Buff


def active_buffs(entries: Iterable[Buff | AppliedEffect]) -> list[Buff]:
    """Preserve plain modifiers; the last wrapped effect with the same identity wins."""
    plain = []
    effects = {}
    for entry in entries:
        if isinstance(entry, AppliedEffect):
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
                grouped[group] = entry
    return [*plain, *ordinary, *(entry.buff for entry in grouped.values())]


def apply_effects(request: ActionRequest, effects: Iterable[AppliedEffect]) -> ActionRequest:
    """Return an independent request with effects routed and refreshed explicitly.

    Durations are metadata: remove expired effects yourself before the next calculation.
    """
    request.validate_context()
    updated = request.model_copy(deep=True)
    for effect in effects:
        effect.validate_target()
        if effect.source_id not in {member.character.id for member in updated.party}:
            raise ValueError('Effect source must belong to the party')
        if effect.target == 'enemy':
            entries = updated.enemy_buffs
        else:
            if effect.target_index is None or effect.target_index >= len(updated.party):
                raise ValueError('Effect target must belong to the party')
            entries = updated.party[effect.target_index].buffs
        entries[:] = [entry for entry in entries
                      if not isinstance(entry, AppliedEffect) or entry.identity != effect.identity]
        entries.append(effect.model_copy(deep=True))
    updated.validate_context()
    return updated


def apply_action_result(request: ActionRequest, result) -> ActionRequest:
    """Carry an action's effects and states forward. Never executes pending follow-ups."""
    updated = apply_effects(request, result.applied_effects)
    updated.health_states = {key: state.model_copy(deep=True) for key, state in result.health_states.items()}
    from gi_simulator.skills.furina.models import FurinaTriggers
    updated.furina_triggers = FurinaTriggers()
    updated.splendor_triggers = {}
    updated.character_states = {key: state.model_copy(deep=True) for key, state in result.character_states.items()}
    updated.equipment_states = {key: state.model_copy(deep=True) for key, state in result.equipment_states.items()}
    if result.constellations is not None:
        updated.constellation_context = result.constellations.context.model_copy(deep=True)
    # Per-action input is not a persistent trigger.
    updated.hit_contexts = None
    updated.rift_created = False
    updated.incoming_damage = None
    updated.cast_type = None
    updated.followup = None
    updated.combat_events = []
    return updated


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
        'hit': True, 'rift_created': False, 'incoming_damage': None,
        'combat_events': [],
    })
    updated.validate_context()
    return updated


def apply_equipment_changes(request, equipment_effects, action_effects):
    """Internal reducer: mutate only the engine-owned request and effect accumulator.

    Equipment hooks return typed substates. Changes for different equipment merge
    without replacing the owner's energy or other equipment state.
    """
    from gi_simulator.equipment.models import EquipmentState
    for change in equipment_effects.state_changes:
        state = request.equipment_states.setdefault(change.source_id, EquipmentState())
        setattr(state, change.state.equipment_key, change.state.model_copy(deep=True))
    action_effects.state_events.extend(equipment_effects.state_events)
    action_effects.applied_effects.extend(equipment_effects.applied_effects)
    action_effects.energy_events.extend(equipment_effects.energy_events)


def switch_active_member(request: ActionRequest, active_index: int):
    """Return (independent request, state events) for an explicit switch; advance no time.

    Re-selecting the active member does not refresh effects. Callers must end
    character stances that prohibit switching before using this helper.
    """
    from gi_simulator.equipment import on_switch
    from gi_simulator.models.actions import ActionEffects
    changes = on_switch(request, active_index)
    updated = request.model_copy(deep=True)
    for identity, state in updated.character_states.items():
        if getattr(state, 'stance', None) == 'flash' and updated.party[active_index].character.id != identity:
            raise ValueError('End Skirk flash stance explicitly before switching off field')
    updated.active_index = active_index
    effects = ActionEffects()
    apply_equipment_changes(updated, changes, effects)
    updated = apply_effects(updated, effects.applied_effects)
    updated.validate_context()
    return updated, effects.state_events
