"""Lazy views over the explicit equipment catalog."""
from collections.abc import Mapping
from gi_simulator.extensions.registry import equipment


class EffectView(Mapping):
    def __init__(self, kind):
        self.kind = kind

    def __iter__(self):
        return (r.key for r in equipment().values() if r.kind == self.kind)

    def __len__(self):
        return sum(r.kind == self.kind for r in equipment().values())

    def __getitem__(self, key):
        registration = equipment().get(f'{self.kind}:{key}')
        if registration is None:
            raise KeyError(key)
        effect = registration.effect()
        return (registration.min_pieces, effect) if self.kind == 'artifact' else effect


WEAPON_EFFECTS = EffectView('weapon')
ARTIFACT_EFFECTS = EffectView('artifact')
