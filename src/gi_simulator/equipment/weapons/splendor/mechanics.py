"""Named combat rules; return descriptions without mutating caller state."""
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models.events import StateEvent
from gi_simulator.equipment.weapons.builds import resolve_weapon_properties
from ...types import EquipmentEffects, StateChange, InputChange
from gi_simulator.extensions.registry import equipment_input
from gi_simulator.engine.action_log import trace_scope
from .definition import SOURCE, STACK_DURATION, SKILL_STACK_LIMIT, HP_STACK_LIMIT
from .buffs import health_stack_bonus, skill_stack_bonus
from ...explanation import explain, collected


def collect_passive_buffs(context):
    skill_bonus_per_stack, hp_bonus_per_stack = resolve_weapon_properties(context.weapon)[3]
    state = context.state.effect('weapon:splendoroftranquilwaters')
    return [
        collected(
            health_stack_bonus(hp_bonus_per_stack, state.hp_stacks),
            SOURCE,
            'stack_bonuses',
            owner_id=context.character.id
        ),
        collected(
            skill_stack_bonus(skill_bonus_per_stack, state.skill_stacks),
            SOURCE,
            'stack_bonuses',
            owner_id=context.character.id
        )
    ]


def stack_health_change_bonuses(context, request, events):
    identity = context.character.id
    key = 'weapon:splendoroftranquilwaters'
    state = context.state.effect(key).model_copy(deep=True)
    triggers = equipment_input(request, identity, key).model_copy(deep=True)
    effects = EquipmentEffects()
    changed = False
    for own, field, limit in (
        (True, 'skill_stacks', SKILL_STACK_LIMIT),
        (False, 'hp_stacks', HP_STACK_LIMIT)
    ):
        if not any(((e.target_id == identity) == own and e.before != e.after for e in events)):
            explain(
                SOURCE,
                'self_health' if own else 'teammate_health',
                owner_id=identity,
                triggered=False,
                reason='no_matching_health_change'
            )
            continue
        gate = 'self_ready' if own else 'teammate_ready'
        ready = getattr(triggers, gate)
        if ready is None:
            raise ValueError('Explicit Splendor health trigger confirmation required')
        if ready:
            before = state.model_dump()
            changed = True
            setattr(state, field, min(limit, getattr(state, field) + 1))
            setattr(triggers, gate, False)
            explain(
                SOURCE,
                'self_health' if own else 'teammate_health',
                owner_id=identity,
                state_before=before,
                state_after=state.model_dump()
            )
            effects.state_events.append(
                StateEvent(
                    source_id=identity,
                    key='splendor.' + field,
                    operation='refresh',
                    duration=STACK_DURATION,
                    amount=1
                )
            )
        else:
            explain(
                SOURCE,
                'self_health' if own else 'teammate_health',
                owner_id=identity,
                triggered=False,
                reason='cooldown_not_ready'
            )
    effects.state_changes.append(StateChange(identity, key, state))
    if changed:
        effects.input_changes.append(InputChange(identity, key, triggers))
    return effects


def expire_window_in_place(state, window):
    """Clear one owned stack window; the caller handles health synchronization."""
    if window == 'skill':
        state.skill_stacks = 0
    elif window == 'hp':
        state.hp_stacks = 0
    else:
        raise ValueError('Unknown Splendor window')


def _expire_splendor(request, source_id, window):
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    source_id = resolve_character_id(source_id)
    updated = request.model_copy(deep=True)
    normalize_extensions(updated)
    member = next((m for m in updated.party if m.character.id == source_id), None)
    if member is None or member.weapon is None or member.weapon.key != 'splendoroftranquilwaters':
        raise ValueError('Splendor expiry requires its equipped holder')
    state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect('weapon:splendoroftranquilwaters')
    expire_window_in_place(state, window)
    from gi_simulator.engine.health import sync_health
    explain(SOURCE, 'expiry', owner_id=source_id, window=window, state_after=state.model_dump())
    sync_health(updated)
    return updated


def expire_splendor(request, source_id, window, *, explanation=None):
    """Expire one independent stack window on a deep copy; optionally explain it."""
    with trace_scope(explanation, phase='expiry'):
        return _expire_splendor(request, source_id, window)
