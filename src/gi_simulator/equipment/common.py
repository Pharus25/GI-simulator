"""Shared resource access; no implicit clock or resource changes."""


def current_energy(character, state):
    """Current elemental energy; characters registered with ``energy_resource='none'`` always have 0."""
    from gi_simulator.extensions.registry import character_registration
    try:
        resource = character_registration(character.id).energy_resource
    except ValueError:
        resource = 'energy'  # Data-only party members use ordinary elemental energy.
    if resource == 'none':
        if state is not None and state.energy not in (None, 0):
            raise ValueError(f'{character.name} has no elemental energy; its burst uses a separate resource')
        return 0
    if state is None or state.energy is None:
        raise ValueError('Conditional equipment requires explicit current elemental energy')
    return state.energy


def energy_not_full(context, source, rule='emblem'):
    """Holder's energy is below its maximum (雾切之回光、飞雷之弦振的能量巴印).

    Characters without elemental energy (``energy_resource='none'``, e.g. 丝柯克) count as not full, as gcsim.
    Unknown maximum or unsupplied current energy count as full, and are recorded as observations.
    """
    from gi_simulator.extensions.registry import character_registration
    from .explanation import observe
    try:
        registration = character_registration(context.character.id)
    except ValueError:
        registration = None
    if registration is not None and registration.energy_resource == 'none':
        return True
    maximum = registration.energy_max if registration is not None else None
    if not maximum:
        observe(source, rule, owner_id=context.character.id, reason='energy_max_unknown')
        return False
    if context.state.energy is None:
        observe(source, rule, owner_id=context.character.id, reason='energy_not_provided')
        return False
    return current_energy(context.character, context.state) < maximum


SKILL_CASTS = ('skill', 'skill_hold')


def cast_kind(request):
    """'skill' / 'burst' when this action casts the caster's Elemental Skill or Burst, else None.

    Burst casts start with ``burst`` (see EXTENDING.md); Skill casts are ``skill`` / ``skill_hold`` plus the
    caster's registered ``skill_casts``. Raw ``Skill`` actions use ``request.cast_type``.
    """
    from gi_simulator.models import SkillAction
    from gi_simulator.extensions.registry import character_registration
    if not isinstance(request.action, SkillAction):
        return request.cast_type
    key = request.action.key
    if key.startswith('burst'):
        return 'burst'
    if key in SKILL_CASTS:
        return 'skill'
    try:
        extra = character_registration(request.action.character_id).skill_casts
    except ValueError:
        extra = ()
    return 'skill' if key in extra else None


def is_sprint(request):
    """Whether this action is the caster's Sprint or Alternate Sprint (gcsim ``OnDash``).

    That is ``dash`` plus the caster's registered ``dash_casts`` (for example Ayaka's ``senho``).
    """
    from gi_simulator.models import SkillAction
    from gi_simulator.extensions.registry import character_registration
    if not isinstance(request.action, SkillAction):
        return False
    if request.action.key == 'dash':
        return True
    try:
        return request.action.key in character_registration(request.action.character_id).dash_casts
    except ValueError:
        return False


def has_arkhe(character):
    """Whether the character has an Arkhe (Pneuma / Ousia), as declared by its registration.

    Data-only party members have no registration and count as having none.
    """
    from gi_simulator.extensions.registry import character_registration
    try:
        return character_registration(character.id).arkhe
    except ValueError:
        return False
