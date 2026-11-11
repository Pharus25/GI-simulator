"""Data-only characters and shared identities stay independent of combat dispatch."""
from dataclasses import replace
from pathlib import Path

import pytest
from pydantic import ValidationError

from gi_simulator import (
    CharacterIdentity, CharacterRegistration, get_character_identity, load_character,
    resolve_character_id, register_character, EscoffierState, SkirkState, FurinaState,
    VodyanitsaState,
)
from gi_simulator.catalog.characters import BUILTIN_CHARACTERS
from gi_simulator.extensions.registry import character_registration
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent


def test_data_only_character_needs_no_mechanism_registration(monkeypatch):
    import gi_simulator.extensions.registry as registry
    monkeypatch.setattr(registry, 'CHARACTERS', {})
    identity = get_character_identity(' KAEYA ')
    assert identity == CharacterIdentity('kaeya', 10000015)
    assert load_character(identity.key).id == identity.character_id
    assert resolve_character_id('kaeya') == identity.character_id
    with pytest.raises(ValueError, match='registration'):
        character_registration('kaeya')


def test_builtin_catalog_does_not_load_mechanisms_or_assets(monkeypatch):
    import gi_simulator.extensions.registry as registry
    def forbidden(*args, **kwargs):
        raise AssertionError('Identity lookup loaded a mechanism or asset')
    monkeypatch.setattr(registry, 'characters', forbidden)
    monkeypatch.setattr(Path, 'read_text', forbidden)
    for key, identity in BUILTIN_CHARACTERS.items():
        assert get_character_identity(key.upper()) is identity
        assert resolve_character_id(key) == identity.character_id


@pytest.mark.parametrize('key', ['escoffier', 'skirk', 'furina', 'vodyanitsa'])
def test_builtin_definition_actions_and_data_share_identity(key):
    identity = get_character_identity(key)
    registration = character_registration(key)
    definition = registration.definition()
    action = definition.action('skill', level=8)
    assert (registration.key, registration.character_id) == (identity.key, identity.character_id)
    assert (action.character_key, action.character_id) == (identity.key, identity.character_id)
    assert action.level == 8
    assert load_character(key).id == identity.character_id
    assert registration.action_loader == f"gi_simulator.skills.{key}.mechanics:build_effects"


def test_shared_identity_builders_support_late_extensions_and_reject_mismatch(monkeypatch):
    import gi_simulator.extensions.registry as registry
    monkeypatch.setattr(registry, 'CHARACTERS', dict(registry.characters()))
    identity = CharacterIdentity('custom_role', 12345678)
    definition = CharacterDefinition.for_character(identity, {
        'hit': DamageComponent(None, None, 'cryo', fixed_multiplier=100, name='test'),
    })
    registration = CharacterRegistration.for_character(identity, definition_loader=lambda: definition)
    register_character(registration)
    assert resolve_character_id('custom_role') == identity.character_id
    assert registration.definition() is definition
    assert definition.action('hit').character_id == definition.damage('hit').source.character_id
    with pytest.raises(ValueError, match='does not match'):
        replace(registration, character_id=12345679).definition()


@pytest.mark.parametrize('model,key', [
    (EscoffierState, 'escoffier'), (SkirkState, 'skirk'),
    (FurinaState, 'furina'), (VodyanitsaState, 'vodyanitsa'),
])
def test_state_owner_constraint_comes_from_shared_identity(model, key):
    state = model()
    assert state.source_id == get_character_identity(key).character_id
    assert model(source_id=key) == state
    assert model.model_validate_json(state.model_dump_json()) == state
    with pytest.raises(ValidationError, match='source must belong'):
        model(source_id=12345678)
    with pytest.raises(ValidationError, match='source must belong'):
        state.source_id = 12345678
    assert state.source_id == get_character_identity(key).character_id
