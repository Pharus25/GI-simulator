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
            effects[entry.identity] = entry.buff
        else:
            plain.append(entry)
    return [*plain, *effects.values()]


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
