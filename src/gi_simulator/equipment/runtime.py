"""Pure buff collection and event dispatch. No clocks or implicit persistence."""
from functools import cached_property
from gi_simulator.equipment.artifacts.stats import artifact_buffs
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models.weapons import validate_weapon_target
from .types import EquipmentContext, EquipmentEffects
from gi_simulator.engine.action_log import trace_scope
from .registry import WEAPON_EFFECTS, ARTIFACT_EFFECTS


def _context(character, *, weapon=None, artifacts=None, state=None, off_field=False, damage_type=None):
    # Party members were validated with their request; only the public entry points check loose inputs.
    return EquipmentContext(character, weapon, artifacts, state.model_copy(deep=True) if state is not None else EquipmentState(), off_field, damage_type)


class _QueryContext(EquipmentContext):
    """Context for read-only buff queries: the holder's state is copied when a handler first reads it.

    Nothing changes the holder's state while its handlers answer a query, so the copy is the same as one taken
    up front; most handlers never read it.
    """
    def __init__(self, character, weapon=None, artifacts=None, state=None, off_field=False, damage_type=None):
        for name, value in (('character', character), ('weapon', weapon), ('artifacts', artifacts),
                            ('off_field', off_field), ('damage_type', damage_type), ('_source', state)):
            object.__setattr__(self, name, value)

    @cached_property
    def state(self):
        return self._source.model_copy(deep=True) if self._source is not None else EquipmentState()


def _query_context(character, *, weapon=None, artifacts=None, state=None, off_field=False, damage_type=None):
    return _QueryContext(character, weapon, artifacts, state, off_field, damage_type)


def _handlers(context):
    if context.weapon is not None:
        # Fail explicitly when data supports a weapon but its effects are not registered.
        yield WEAPON_EFFECTS[context.weapon.key]
    if context.artifacts is not None:
        for key, count in context.artifacts.sets.items():
            registration = ARTIFACT_EFFECTS.get(key)
            if registration is not None and count >= registration[0]:
                yield registration[1]


def collect_weapon_buffs(character, weapon, *, off_field=False, equipment_state=None):
    validate_weapon_target(character, weapon)
    context = _query_context(character, weapon=weapon, state=equipment_state, off_field=off_field)
    return [buff for handler in _handlers(context) for buff in handler.collect_buffs(context)]


def collect_buffs(character, *, weapon=None, artifacts=None, equipment_state=None,
                  off_field=False, damage_type=None):
    """Read modifiers once for damage, healing (damage_type=None), or logs; never trigger effects."""
    validate_weapon_target(character, weapon)
    context = _query_context(character, weapon=weapon, artifacts=artifacts, state=equipment_state,
                             off_field=off_field, damage_type=damage_type)
    return [*artifact_buffs(artifacts, character),
            *(buff for handler in _handlers(context) for buff in handler.collect_buffs(context))]


def _member_context(request, index, *, query=False):
    member = request.party[index]
    return (_query_context if query else _context)(
        member.character, weapon=member.weapon, artifacts=member.artifacts,
        state=request.equipment_states.get(member.character.id), off_field=index != request.active_index)


def collect_hit_buffs(request, skill, hit_context):
    """Hit-scoped buffs from the caster's equipment, collected after the hit's elemental state is known."""
    context = _member_context(request, request.caster_index)
    context = _context(context.character, weapon=context.weapon, artifacts=context.artifacts, state=context.state,
                       off_field=context.off_field, damage_type=skill.damage_type)
    buffs = []
    for handler in _handlers(context):
        with trace_scope(phase='hit'):
            buffs.extend(handler.hit_buffs(context, request, skill, hit_context))
    return buffs


def collect_party_hit_modifiers(request, skill, hit_context):
    """Hit modifiers from every party member's equipment for the caster's current hit."""
    modifiers = []
    for holder in range(len(request.party)):
        context = _member_context(request, holder)
        for handler in _handlers(context):
            with trace_scope(phase='hit'):
                modifier = handler.party_hit(context, request, skill, hit_context)
            if modifier is not None:
                modifiers.append(modifier)
    return modifiers


def collect_party_equipment_buffs(request, index):
    """Buffs that party members' equipment grants member ``index`` (read-only query)."""
    buffs = []
    for holder in range(len(request.party)):
        context = _member_context(request, holder, query=True)
        for handler in _handlers(context):
            buffs.extend(handler.party_buffs(context, request, index))
    return buffs


def _dispatch(request, hook, *args):
    context = _member_context(request, request.caster_index)
    effects = EquipmentEffects()
    for handler in _handlers(context):
        with trace_scope(phase={'on_cast': 'cast', 'after_damage': 'damage', 'on_hit': 'hit',
                                'after_healing': 'healing'}.get(hook, hook)):
            effects.extend(getattr(handler, hook)(context, *args))
    return effects


def on_cast(request):
    """The caster's ``on_cast``, then every member's ``on_party_cast`` (observers of anyone's cast)."""
    effects = _dispatch(request, 'on_cast', request)
    for index in range(len(request.party)):
        context = _member_context(request, index)
        for handler in _handlers(context):
            with trace_scope(phase='cast'):
                effects.extend(handler.on_party_cast(context, request))
    return effects


def on_enemy_defeat(request, owner_id):
    """Equipment of the character who reduced an enemy with HP to 0."""
    effects = EquipmentEffects()
    for index, member in enumerate(request.party):
        if member.character.id != owner_id:
            continue
        context = _member_context(request, index)
        for handler in _handlers(context):
            with trace_scope(phase='enemy_defeat'):
                effects.extend(handler.on_enemy_defeat(context, request))
    return effects


def after_damage(request, skill, result, hit_context=None):
    effects = _dispatch(request, 'after_damage', skill, result)
    if hit_context is not None:
        effects.extend(_dispatch(request, 'on_hit', request, skill, result, hit_context))
    return effects


def incoming_damage_multiplier(request):
    """Product of the caster's equipment factors on the damage it is about to take (``request.incoming_damage``),
    including its summed RES increases for ``request.incoming_element`` (base RES taken as 0%)."""
    from gi_simulator.engine.damage import resistance_multiplier
    context = _member_context(request, request.caster_index, query=True)
    element = request.incoming_element or 'physical'
    multiplier, resistance = 1, 0
    for handler in _handlers(context):
        with trace_scope(phase='incoming_damage'):
            multiplier *= handler.incoming_damage_multiplier(context, request)
            resistance += handler.resistance_bonus(context, request).get(element, 0)
    return multiplier * resistance_multiplier(resistance / 100)


def on_event(request, event):
    effects = EquipmentEffects()
    for index in range(len(request.party)):
        context = _member_context(request, index)
        for handler in _handlers(context):
            with trace_scope(phase='event'):
                effects.extend(handler.on_event(context, request, event))
    return effects


def after_healing(request, healings):
    """Aggregate one action's healing targets; its new buffs apply to subsequent actions."""
    return _dispatch(request, 'after_healing', request, healings)


def on_switch(request, next_active_index):
    """Describe both outgoing and incoming effects without changing active_index."""
    request.validate_context()
    if type(next_active_index) is not int or not 0 <= next_active_index < len(request.party):
        raise ValueError('Active index must refer to a party member')
    effects = EquipmentEffects()
    if next_active_index == request.active_index:
        return effects
    for index, entering in ((request.active_index, False), (next_active_index, True)):
        context = _member_context(request, index)
        for handler in _handlers(context):
            with trace_scope(phase='switch'):
                effects.extend(handler.on_switch(context, entering=entering))
                if not entering:
                    effects.extend(handler.on_transition(context, request, next_active_index))
    return effects


def equipped_registrations(member):
    """Yield the active weapon and sets using the existing registration thresholds."""
    from gi_simulator.extensions.registry import equipment_registration
    if member.weapon:
        yield equipment_registration(f'weapon:{member.weapon.key}')
    for key, count in (member.artifacts.sets.items() if member.artifacts else []):
        registration = equipment_registration(f'artifact:{key}')
        if count >= registration.min_pieces:
            yield registration


def party_dispatch(request, hook, event):
    """Read a separate event/context snapshot for every equipment observer."""
    observers = []
    for index, member in enumerate(request.party):
        for registration in equipped_registrations(member):
            key = registration.qualified_key
            handler = registration.effect()
            from .types import EquipmentEffect
            if getattr(type(handler), hook) is getattr(EquipmentEffect, hook):
                continue
            observers.append((handler.hook_order.get(hook, 100), index,
                              0 if registration.kind == 'weapon' else 1, key, handler))
    effects = EquipmentEffects()
    for _, index, _, _, handler in sorted(observers, key=lambda item: item[:4]):
        context = _member_context(request, index)
        snapshot = [e.model_copy(deep=True) for e in event] if isinstance(event, list) else event.model_copy(deep=True)
        with trace_scope(phase={'on_health_events': 'health', 'on_energy_event': 'energy',
                                'on_reaction': 'reaction'}.get(hook, hook.removeprefix('on_'))):
            effects.extend(getattr(handler, hook)(context, request.model_copy(deep=True), snapshot))
    return effects
