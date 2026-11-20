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
