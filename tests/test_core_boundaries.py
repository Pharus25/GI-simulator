"""Core modules stay independent of concrete characters, weapons and artifact sets.

New content should only add its own package and a registration in
``extensions/builtins.py``; these checks fail if core code names it directly.
"""
import ast
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import TypeAdapter, ValidationError

ROOT = Path(__file__).resolve().parents[1] / 'src' / 'gi_simulator'
CONCRETE_PARENTS = ('skills', 'equipment/weapons', 'equipment/artifacts')
ALLOWED = {'extensions/builtins.py'}


def concrete_packages():
    """Every implementation package, discovered from disk so new content is covered automatically."""
    packages = set()
    for parent in CONCRETE_PARENTS:
        for path in (ROOT / parent).iterdir():
            if path.is_dir() and (path / '__init__.py').exists():
                packages.add('gi_simulator.' + f'{parent}/{path.name}'.replace('/', '.'))
    return packages


def imported_modules(path):
    tree = ast.parse(path.read_text(encoding='utf-8'))
    package = ['gi_simulator', *path.relative_to(ROOT).parent.parts]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield node.lineno, alias.name
        elif isinstance(node, ast.ImportFrom):
            base = package[:len(package) - node.level + 1] if node.level else []
            module = '.'.join([*base, *([node.module] if node.module else [])])
            yield node.lineno, module
            for alias in node.names:
                yield node.lineno, f'{module}.{alias.name}'


def test_concrete_packages_are_discovered():
    packages = concrete_packages()
    assert 'gi_simulator.skills.skirk' in packages
    assert 'gi_simulator.equipment.weapons.azurelight' in packages
    assert 'gi_simulator.equipment.artifacts.golden_troupe' in packages


def test_core_modules_do_not_import_concrete_packages():
    packages = concrete_packages()
    violations = []
    for path in sorted(ROOT.rglob('*.py')):
        relative = path.relative_to(ROOT).as_posix()
        owner = 'gi_simulator.' + '.'.join(path.relative_to(ROOT).parent.parts)
        if relative in ALLOWED or any(owner == p or owner.startswith(p + '.') for p in packages):
            continue
        if relative == '__init__.py':
            continue  # Public facade: re-exports built-ins lazily through _BUILTIN_EXPORTS.
        for line, module in imported_modules(path):
            if any(module == p or module.startswith(p + '.') for p in packages):
                violations.append(f'{relative}:{line} imports {module}')
    assert not violations, 'Core modules must use the registry instead:\n' + '\n'.join(sorted(set(violations)))


def test_importing_the_package_loads_no_concrete_implementation():
    code = ('import sys, gi_simulator, gi_simulator.models; '
            'print(sorted(m for m in sys.modules if m.startswith(('
            "'gi_simulator.skills.', 'gi_simulator.equipment.weapons.', 'gi_simulator.equipment.artifacts.'))))")
    output = subprocess.run([sys.executable, '-c', code], check=True, capture_output=True, text=True,
                            cwd=ROOT.parents[1]).stdout.strip()
    loaded = eval(output)
    concrete = [m for m in loaded if any(m == p or m.startswith(p + '.') for p in concrete_packages())]
    assert concrete == []


def test_builtin_models_remain_public_and_lazy():
    import gi_simulator
    from gi_simulator import SkirkState, VortexEvent
    from gi_simulator.skills.skirk.models import SkirkState as direct
    from gi_simulator.skills.vodyanitsa.models import VortexEvent as direct_event
    assert SkirkState is direct and VortexEvent is direct_event
    for name in gi_simulator._BUILTIN_EXPORTS:
        assert name in gi_simulator.__all__
        assert getattr(gi_simulator, name) is not None
    with pytest.raises(AttributeError):
        gi_simulator.NotAnExport


# Registered combat events -------------------------------------------------------------------

def test_registered_character_events_validate_by_kind():
    from gi_simulator.models.events import CombatEvent, ReactionEvent, combat_event_models
    from gi_simulator.skills.vodyanitsa.models import VortexEvent, StellarDamageEvent
    models = combat_event_models()
    assert models['reaction'] is ReactionEvent
    assert models['vortex_created'] is VortexEvent and models['stellar_damage'] is StellarDamageEvent
    adapter = TypeAdapter(CombatEvent)
    event = adapter.validate_python({'kind': 'vortex_created', 'source_id': 'vodyanitsa'})
    assert type(event) is VortexEvent
    assert adapter.validate_json(adapter.dump_json(event)) == event
    assert adapter.dump_python(event) == event.model_dump()


def test_unknown_or_unregistered_events_are_rejected():
    from gi_simulator.models.base import StrictModel
    from gi_simulator.models.events import CombatEvent
    adapter = TypeAdapter(CombatEvent)
    with pytest.raises(ValidationError, match='Unknown combat event kind'):
        adapter.validate_python({'kind': 'not_an_event', 'source_id': 'skirk'})

    class Stray(StrictModel):
        kind: str = 'stray'
    with pytest.raises(ValidationError, match='Unregistered combat event model'):
        adapter.validate_python(Stray())


def test_event_models_require_unique_literal_kinds(monkeypatch):
    from typing import Literal
    from dataclasses import replace
    import gi_simulator.extensions.registry as registry
    from gi_simulator.models.base import StrictModel
    from gi_simulator.models.events import combat_event_models

    class Clash(StrictModel):
        kind: Literal['reaction'] = 'reaction'

    original = registry.characters()
    patched = dict(original)
    patched['skirk'] = replace(original['skirk'], event_models=(Clash,))
    monkeypatch.setattr(registry, 'CHARACTERS', patched)
    with pytest.raises(ValueError, match='Duplicate combat event kind: reaction'):
        combat_event_models()


# Energy resource ----------------------------------------------------------------------------

def test_energy_resource_is_declared_by_registration():
    from types import SimpleNamespace
    from gi_simulator.equipment.common import current_energy
    from gi_simulator.extensions.registry import character_registration
    assert character_registration('skirk').energy_resource == 'none'
    assert character_registration('furina').energy_resource == 'energy'
    skirk = SimpleNamespace(id=character_registration('skirk').character_id, name='Skirk')
    furina = SimpleNamespace(id=character_registration('furina').character_id, name='Furina')
    assert current_energy(skirk, None) == 0
    assert current_energy(skirk, SimpleNamespace(energy=0)) == 0
    with pytest.raises(ValueError, match='no elemental energy'):
        current_energy(skirk, SimpleNamespace(energy=10))
    assert current_energy(furina, SimpleNamespace(energy=35)) == 35
    with pytest.raises(ValueError, match='explicit current elemental energy'):
        current_energy(furina, None)


def test_energy_resource_none_rejects_an_energy_maximum(monkeypatch):
    import gi_simulator.extensions.registry as registry
    from gi_simulator.extensions.registry import CharacterRegistration, register_character
    monkeypatch.setattr(registry, 'CHARACTERS', dict(registry.characters()))
    with pytest.raises(ValueError, match="requires energy_max to be 0 or None"):
        register_character(CharacterRegistration(key='testrole', character_id=10000005,
                                                 energy_max=40, energy_resource='none'))


# Talent categories --------------------------------------------------------------------------

@pytest.mark.parametrize(('action', 'expected'), [
    ('normal', 'normal'), ('normal_attack_3', 'normal'), ('charged_attack', 'normal'),
    ('high_plunge', 'normal'), ('dash', 'normal'), ('skill', 'skill'), ('skill_hold', 'skill'),
    ('burst', 'burst'),
])
def test_generic_talent_categories(action, expected):
    from gi_simulator.battle.config import _talent_category
    assert _talent_category(action) == expected


def test_character_specific_talent_categories_come_from_the_adapter():
    from gi_simulator.battle.config import _talent_category
    from gi_simulator.battle.hooks import BattleAdapter, load_adapter
    from gi_simulator.extensions.registry import character_registration
    skirk = load_adapter(character_registration('skirk'))
    assert _talent_category('flash_normal_attack_5', skirk) == 'normal'
    assert _talent_category('flash_charged_attack', skirk) == 'normal'
    assert _talent_category('burst_extinction', skirk) == 'burst'
    with pytest.raises(ValueError, match='Unsupported action'):
        _talent_category('burst_extinction', load_adapter(character_registration('furina')))
    with pytest.raises(ValueError, match='talent_categories values'):
        BattleAdapter(talent_categories={'odd': 'passive'})
