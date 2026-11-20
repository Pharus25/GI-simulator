"""Read the same mechanism declarations used to generate the reference guide."""
from collections.abc import Iterable
from typing import Literal

from gi_simulator.extensions.registry import characters, equipment, resolve
from gi_simulator.models.base import StrictModel


class MechanismInfo(StrictModel):
    """A discoverable rule; this describes behavior without executing it."""

    id: str
    source: str
    name: str
    phase: str
    condition: str
    effect: str
    implementation: str
    # 'live'：该增益总在命中时读取，任何锁面板都不冻结它（对应 gcsim 在伤害时结算的攻击修正）。
    snapshot: Literal['frozen', 'live'] = 'frozen'


def list_mechanisms(source: str | None = None) -> list[MechanismInfo]:
    """List registered rules, optionally restricted to e.g. ``character:furina``.

    Bare character keys are accepted. Extensions without a mechanism catalog
    contribute no entries. Returned entries are independent
    models, so editing a result cannot change the registered declarations.
    """
    if source is not None and ':' not in source:
        source = f'character:{source}'
    registrations = [
        *((f'character:{r.key}', r) for r in characters().values()),
        *((r.qualified_key, r) for r in equipment().values()),
    ]
    result: list[MechanismInfo] = []
    seen: set[str] = set()
    for key, registration in registrations:
        if source is not None and source != key:
            continue
        declarations = resolve(registration.mechanisms_loader)
        if declarations is None:
            continue
        declarations: Iterable[dict] = declarations() if callable(declarations) else declarations
        for declaration in declarations:
            entry = MechanismInfo.model_validate({'source': key, **declaration})
            if entry.source != key or not entry.id.startswith(f'{key}.'):
                raise ValueError(f'Mechanism source does not match registration: {entry.id}')
            if entry.id in seen:
                raise ValueError(f'Duplicate mechanism ID: {entry.id}')
            seen.add(entry.id)
            result.append(entry)
    # Main/substat conversion is shared by every artifact build, not one set.
    if source is None or source == 'artifact:stats':
        from gi_simulator.equipment.artifacts.stats import MECHANISMS
        for declaration in MECHANISMS:
            entry = MechanismInfo.model_validate({'source': 'artifact:stats', **declaration})
            if entry.id in seen:
                raise ValueError(f'Duplicate mechanism ID: {entry.id}')
            seen.add(entry.id)
            result.append(entry)
    return result


def live_mechanism_ids() -> set[str]:
    """Mechanisms declared ``snapshot='live'``; stat snapshots keep reading them at hit time."""
    return {m.id for m in list_mechanisms() if m.snapshot == 'live'}
