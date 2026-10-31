"""Shared resource access; no implicit clock or resource changes."""
from gi_simulator.catalog.characters import SKIRK

def current_energy(character, state):
    if character.id == SKIRK.character_id:
        if state is not None and state.energy not in (None, 0):
            raise ValueError('Skirk has no elemental energy; subtlety is a separate resource')
        return 0
    if state is None or state.energy is None:
        raise ValueError('Conditional equipment requires explicit current elemental energy')
    return state.energy
