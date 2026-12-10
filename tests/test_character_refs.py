"""Readable public character references retain numeric engine identities."""
import json
from pathlib import Path

import pytest
from pydantic import TypeAdapter, ValidationError

from gi_simulator import (
    ActionRequest, ActionResult, CharacterInputs, CharacterStates, EquipmentInputs,
    EquipmentState, FavoniusInputs, FurinaState, FurinaTriggers, HealthChange,
    HealthState, HitContext, NightsoulBurstEvent, PartyMember, ReactionEvent, Skill,
    SkirkHitInputs, SkirkState, SplendorState, SplendorTriggers, StellarDamageEvent,
    VortexEvent, apply_action_result, apply_health_changes, calculate_action,
    expire_splendor, expire_furina, get_character_report, get_character_state, get_equipment_state,
    get_health_state, initialize_health, load_character, load_constellations,
    load_skill_parameters, load_weapon, record_combat_events, resolve_character_id,
    select_enka_character, switch_active_member, ThrillingTalesState,
)
from gi_simulator.skills.escoffier import actions as escoffier
from gi_simulator.skills.furina import actions as furina


@pytest.mark.parametrize('reference', ['furina', ' FURINA ', 10000089, ' 10000089 '])
def test_registered_references_need_no_assets(monkeypatch, reference):
    def forbidden(*args, **kwargs):
        raise AssertionError('A registered reference read an asset')
    monkeypatch.setattr(Path, 'read_text', forbidden)
    assert resolve_character_id(reference) == 10000089


def test_unregistered_keys_read_only_metadata_and_follow_asset_override(monkeypatch, tmp_path):
    metadata = tmp_path / 'genshindb/ChineseSimplified/characters'
    metadata.mkdir(parents=True)
    (metadata / 'aether.json').write_text(json.dumps({'id': 10000005}), encoding='utf-8')
    monkeypatch.setenv('GI_SIMULATOR_ASSETS', str(tmp_path))
    assert resolve_character_id(' AETHER ') == 10000005
    # No global cache: data-root changes and newly registered extensions stay visible.
    (metadata / 'aether.json').write_text(json.dumps({'id': 12345}), encoding='utf-8')
    assert resolve_character_id('aether') == 12345
    with pytest.raises(ValueError, match='Unknown character'):
        resolve_character_id('unknowncharacter')


@pytest.mark.parametrize('reference', [True, False, 0, -1, 1.5, None, '', '0', '-1', '１２', '../aether'])
def test_invalid_character_references(reference):
    with pytest.raises(ValueError):
        resolve_character_id(reference)


def test_missing_assets_explain_how_to_download(monkeypatch, tmp_path):
    monkeypatch.setenv('GI_SIMULATOR_ASSETS', str(tmp_path / 'missing'))
    with pytest.raises(FileNotFoundError, match='update_game_data'):
        resolve_character_id('aether')
    assert resolve_character_id('furina') == 10000089
    assert resolve_character_id(12345678) == 12345678


def test_late_extension_registration_is_resolved_without_assets(monkeypatch):
    import gi_simulator.extensions.registry as registry
    monkeypatch.setattr(registry, 'CHARACTERS', dict(registry.characters()))
    registry.register_character(registry.CharacterRegistration('new_role', 12345678))
    assert resolve_character_id(' NEW_ROLE ') == 12345678


def test_existing_loaders_accept_normalized_english_keys():
    assert load_character(' AETHER ').id == 10000005
    assert load_character(' 芙宁娜 ').id == 10000089
    assert load_character('10000005-504').id == 10000005
    assert load_skill_parameters(' FURINA ') == load_skill_parameters(10000089)
    assert load_constellations(' ESCOFFIER ') == load_constellations(10000112)


def test_character_and_equipment_payload_keys_are_canonicalized():
    entries = TypeAdapter(CharacterInputs).validate_python({' FURINA ': FurinaTriggers(c4_ready=True)})
    assert list(entries) == [10000089]
    context = HitContext(character_inputs={'skirk': SkirkHitInputs(wither_ready=True)},
        equipment_inputs={'aether': {'weapon:favoniussword': FavoniusInputs(ready=True)}})
    assert list(context.character_inputs) == [10000114]
    assert list(context.equipment_inputs) == [10000005]
    encoded = context.model_dump_json()
    assert HitContext.model_validate_json(encoded) == context


@pytest.mark.parametrize('schema, payload', [
    (CharacterStates, {'furina': FurinaState(), 10000089: FurinaState()}),
    (EquipmentInputs, {'aether': {}, 10000005: {}}),
])
def test_duplicate_name_and_id_owners_are_rejected(schema, payload):
    with pytest.raises(ValidationError, match='Duplicate'):
        TypeAdapter(schema).validate_python(payload)


def request():
    return ActionRequest(action=furina.cast_burst(), party=[
        PartyMember(character=load_character('furina'), constellation=4,
                    weapon=load_weapon('splendoroftranquilwaters')),
        PartyMember(character=load_character('aether')),
    ], character_states={'furina': FurinaState()},
       equipment_states={'furina': EquipmentState(energy=0)})


def test_health_names_defaults_changes_and_lookup():
    original = request()
    updated = initialize_health(original, {' FURINA ': 0.5})
    assert original.health_states == {}
    hp = get_health_state(updated, 'furina')
    assert hp.current / hp.maximum == pytest.approx(0.5)
    teammate = get_health_state(updated, 'aether')
    assert teammate.current == teammate.maximum
    updated.equipment_inputs = {'furina': {
        'weapon:splendoroftranquilwaters': SplendorTriggers(teammate_ready=False)}}
    changed, events, _ = apply_health_changes(updated, [
        HealthChange(source_id='furina', target_id='aether', amount=-100, reason='damage')])
    assert events[0].source_id == 10000089 and events[0].target_id == 10000005
    assert get_health_state(changed, 'aether').current == teammate.maximum - 100
    assert get_health_state(updated, 'aether').current == teammate.maximum
    for ratios, message in [({'furina': 0.5, 10000089: 0.6}, 'Duplicate'),
                            ({'skirk': 0.5}, 'Unknown health target')]:
        with pytest.raises(ValueError, match=message):
            initialize_health(original, ratios)


def test_state_dictionary_keys_duplicates_and_json_round_trip():
    snapshot = request()
    snapshot.health_states = {'furina': HealthState(current=500, maximum=1000)}
    assert list(snapshot.health_states) == [10000089]
    result = ActionResult(health_states=snapshot.health_states,
                          character_states=snapshot.character_states,
                          equipment_states=snapshot.equipment_states)
    assert ActionResult.model_validate_json(result.model_dump_json()) == result
    with pytest.raises(ValidationError, match='Duplicate'):
        snapshot.equipment_states = {'furina': EquipmentState(), 10000089: EquipmentState()}
    with pytest.raises(ValidationError, match='Duplicate'):
        request().health_states = {'furina': HealthState(current=1, maximum=1),
                                   10000089: HealthState(current=1, maximum=1)}


def test_named_copy_updates_match_numeric_execution_without_mutating_input():
    snapshot = initialize_health(request())
    for action in (furina.cast_burst(), furina.cast_skill()):
        snapshot.action = action
        snapshot = apply_action_result(snapshot, calculate_action(snapshot))
    triggers = {'weapon:splendoroftranquilwaters': SplendorTriggers(self_ready=True, teammate_ready=True)}
    named = snapshot.model_copy(deep=True, update={
        'action': furina.cast_usher(), 'character_inputs': {'furina': FurinaTriggers(c4_ready=True)},
        'equipment_inputs': {'furina': triggers},
    })
    numeric = snapshot.model_copy(deep=True, update={
        'action': furina.cast_usher(), 'character_inputs': {10000089: FurinaTriggers(c4_ready=True)},
        'equipment_inputs': {10000089: triggers},
    })
    original = named.model_dump(warnings=False)
    result = calculate_action(named)
    assert result == calculate_action(numeric)
    assert named.model_dump(warnings=False) == original
    carried = apply_action_result(named, result)
    assert all(type(k) is int for k in carried.character_states)
    assert get_character_state(carried, 'furina') is carried.character_states[10000089]
    assert get_equipment_state(result, 'furina') is result.equipment_states[10000089]


def test_nested_named_hit_input_is_validated_and_consumed_on_engine_copy():
    snapshot = ActionRequest(action=Skill(name='hit', multiplier=100, element='cryo', damage_type='skill'),
        party=[PartyMember(character=load_character('aether'), weapon=load_weapon('favoniussword'))],
        hit_contexts=[HitContext(critical=True)])
    snapshot.hit_contexts[0].equipment_inputs['aether'] = {
        'weapon:favoniussword': FavoniusInputs(ready=True, proc=True)}
    original = snapshot.model_dump(warnings=False)
    result = calculate_action(snapshot)
    assert result.energy_events[0].source_id == 10000005
    assert snapshot.model_dump(warnings=False) == original


def test_named_state_copy_updates_work_in_lookup_and_expiry():
    state = FurinaState(burst_active=True, fanfare=100)
    snapshot = request().model_copy(update={'character_states': {'furina': state}})
    assert get_character_state(snapshot, 'furina') is state
    expired = expire_furina(snapshot, 'burst')
    assert get_character_state(expired, 'furina').fanfare == 0
    assert state.fanfare == 100
    assert list(snapshot.character_states) == ['furina']


def test_switch_preserves_named_equipment_cooldown_from_copy_update():
    state = EquipmentState(effects={
        'weapon:thrillingtalesofdragonslayers': ThrillingTalesState(ready=False)})
    snapshot = ActionRequest(action=Skill(name='test', multiplier=100, element='hydro'), party=[
        PartyMember(character=load_character('barbara'), weapon=load_weapon('thrillingtalesofdragonslayers')),
        PartyMember(character=load_character('aether')),
    ]).model_copy(update={'equipment_states': {'barbara': state}})
    switched, events = switch_active_member(snapshot, 1)
    assert events == [] and switched.party[1].buffs == []
    assert list(switched.equipment_states) == [10000014]
    assert list(snapshot.equipment_states) == ['barbara']
    assert snapshot.active_index == 0


def test_party_and_equipment_checks_still_apply_to_named_inputs():
    snapshot = request()
    for field, value, message in [
        ('character_inputs', {'skirk': {}}, 'source'),
        ('equipment_inputs', {'aether': {'weapon:splendoroftranquilwaters': SplendorTriggers()}}, 'equipped'),
        ('equipment_inputs', {'furina': {}, 10000089: {}}, 'Duplicate'),
    ]:
        invalid = snapshot.model_copy(deep=True, update={field: value})
        with pytest.raises(ValueError, match=message):
            calculate_action(invalid)


@pytest.mark.parametrize('event', [
    ReactionEvent(source_id='furina', reaction='freeze', elements=['hydro', 'cryo']),
    NightsoulBurstEvent(source_id='furina'),
    VortexEvent(kind='vortex_created', source_id='furina'),
    StellarDamageEvent(source_id='furina', base_damage=1000),
])
def test_external_event_sources_are_numeric_and_party_checked(event):
    assert event.source_id == 10000089
    record_combat_events(request(), [event])
    outsider = event.model_copy(update={'source_id': resolve_character_id('skirk')})
    with pytest.raises(ValueError, match='party'):
        record_combat_events(request(), [outsider])


def test_skirk_sources_retain_uniqueness_and_owner_checks():
    assert SkirkState(crossing_sources=['escoffier', 'aether']).crossing_sources == [10000112, 10000005]
    with pytest.raises(ValidationError, match='unique'):
        SkirkState(crossing_sources=['aether', 10000005])
    with pytest.raises(ValidationError, match='herself'):
        SkirkState(crossing_sources=['skirk'])


def test_expiry_and_report_helpers_use_names():
    snapshot = request()
    snapshot.equipment_states = {'furina': EquipmentState(effects={
        'weapon:splendoroftranquilwaters': SplendorState(skill_stacks=3)})}
    expired = expire_splendor(snapshot, ' FURINA ', 'skill')
    assert get_equipment_state(expired, 'furina').effect('weapon:splendoroftranquilwaters').skill_stacks == 0
    assert get_equipment_state(snapshot, 'furina').effect('weapon:splendoroftranquilwaters').skill_stacks == 3
    with pytest.raises(ValueError, match='equipped holder'):
        expire_splendor(snapshot, 'aether', 'skill')
    result = calculate_action(ActionRequest(action=escoffier.cast_skill(), party=[
        PartyMember(character=load_character('escoffier'), constellation=6)]))
    assert get_character_report(result, 'escoffier') is result.character_reports[10000112]
    with pytest.raises(KeyError):
        get_character_report(ActionResult(), 'furina')


def test_showcase_selection_uses_identity_independent_of_display_language():
    actor = load_character('furina')
    actor.name = 'localized display name'
    assert select_enka_character([actor], ' FURINA ') is actor
    assert select_enka_character([actor], 10000089) is actor
    with pytest.raises(ValueError, match='not visible'):
        select_enka_character([actor], 'skirk')
    with pytest.raises(ValueError, match='Multiple'):
        select_enka_character([actor, actor], 'furina')
