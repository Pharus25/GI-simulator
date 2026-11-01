"""New role parameter exports need no character-name branches in the data reader."""
from dataclasses import replace
import json

import pytest

from gi_simulator import CharacterIdentity, CharacterRegistration, load_skill_parameters, register_character
from gi_simulator.data.upstream import read_skill_parameters
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent


@pytest.fixture
def custom_role(monkeypatch, tmp_path):
    import gi_simulator.extensions.registry as registry
    monkeypatch.setattr(registry, 'CHARACTERS', dict(registry.characters()))
    identity = CharacterIdentity('parameter_test_role', 12345678)
    definition = CharacterDefinition.for_character(identity, {
        'hit': DamageComponent('combat2', 'param1', 'hydro', damage_type='skill'),
        'fixed': DamageComponent(None, None, 'hydro', fixed_multiplier=100, name='Fixed hit'),
    }, extra_parameters={
        'heal_percent': ('combat2', 'param2'),
        'heal_flat': ('combat2', 'param3'),
    })
    register_character(CharacterRegistration.for_character(identity, definition_loader=lambda: definition))
    root = tmp_path / 'genshindb'
    (root / 'stats').mkdir(parents=True)
    (root / 'ChineseSimplified/talents').mkdir(parents=True)
    raw = {'combat2': {
        'param1': list(range(1, 16)),
        'param2': [i / 100 for i in range(1, 16)],
        'param3': list(range(1001, 1016)),
    }}
    (root / 'stats/talents.json').write_text(json.dumps({identity.key: raw}), encoding='utf-8')
    (root / f'ChineseSimplified/talents/{identity.key}.json').write_text(json.dumps({
        'combat2': {'name': 'Test skill', 'attributes': {'labels': ['Damage|{param1:F1P}']}},
    }), encoding='utf-8')
    monkeypatch.setenv('GI_SIMULATOR_ASSETS', str(tmp_path))
    return definition, root, raw


@pytest.mark.parametrize('level', [1, 10, 15])
def test_unseen_role_shares_named_parameters_with_public_query(custom_role, level):
    definition, root, _ = custom_role
    assert load_skill_parameters(definition.key, level=level) == {
        'hit': level, 'heal_percent': level / 100, 'heal_flat': 1000 + level,
    }
    for name in ('hit', 'heal_percent', 'heal_flat'):
        assert definition.named_parameter(name, level, directory=root) == load_skill_parameters(
            definition.key, level=level)[name]


def test_nested_export_layout_preserves_grouping_and_aliases(custom_role, monkeypatch):
    import gi_simulator.extensions.registry as registry
    definition, _, _ = custom_role
    grouped = replace(definition, parameter_layout={
        'attack': [['hit'], ['hit', 'hit']], 'healing': 'heal_flat',
    })
    monkeypatch.setitem(registry.CHARACTERS, definition.key,
        replace(registry.character_registration(definition.key), definition_loader=lambda: grouped))
    assert load_skill_parameters(definition.key, level=10) == {
        'attack': [[10], [10, 10]], 'healing': 1010,
    }


def test_query_results_do_not_mutate_later_exports(custom_role):
    definition, _, _ = custom_role
    arrays = read_skill_parameters(definition.key)
    arrays['heal_flat'][9] = -1
    assert load_skill_parameters(definition.key)['heal_flat'] == 1010


def test_extra_parameters_are_validated_in_staged_data(custom_role):
    definition, root, raw = custom_role
    definition.validate_components(root)
    raw['combat2']['param3'] = [1000] * 14
    (root / 'stats/talents.json').write_text(json.dumps({definition.key: raw}), encoding='utf-8')
    with pytest.raises(ValueError, match='15 finite'):
        definition.validate_components(root)


def test_invalid_bindings_fail_instead_of_silently_exporting_wrong_data(custom_role):
    definition, root, raw = custom_role
    with pytest.raises(KeyError):
        replace(definition, parameter_layout={'wrong': 'unknown'}).export_parameters(raw)
    with pytest.raises(ValueError, match='Fixed damage'):
        definition.named_parameter('fixed', 10, directory=root)
    with pytest.raises(ValueError, match='Duplicate parameter'):
        replace(definition, extra_parameters={'hit': ('combat2', 'param2')}).export_parameters(raw)


def test_missing_definition_has_explicit_error(monkeypatch):
    import gi_simulator.extensions.registry as registry
    monkeypatch.setattr(registry, 'CHARACTERS', dict(registry.characters()))
    register_character(CharacterRegistration('empty_role', 12345679))
    with pytest.raises(ValueError, match='no skill definition'):
        read_skill_parameters('empty_role')
