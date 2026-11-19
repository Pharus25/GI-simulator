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
