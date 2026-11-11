"""Equipment dispatch, pure reads, explicit switches and independent owner states."""
import pytest

from gi_simulator import (
    ActionRequest, AzurelightState, EquipmentState, FinaleState, GoldenTroupeState,
    PartyMember, SimulationRequest, Skill, SkirkState, apply_action_result,
    artifacts_from_stats, calculate_action, calculate_damage, load_character,
    load_weapon, switch_active_member,
)
from gi_simulator.equipment import collect_buffs, on_cast, after_healing, on_switch
from gi_simulator.equipment.registry import WEAPON_EFFECTS, ARTIFACT_EFFECTS
from gi_simulator.engine.effects import apply_equipment_changes
from gi_simulator.models import ActionEffects
from gi_simulator.skills.escoffier import actions as escoffier


def build(key='goldentroupe', count=4):
    return artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='cryo_damage_bonus', circlet='crit_damage'),
        substats={}, sets={key: count})


def golden_request():
    return ActionRequest(action=escoffier.cast_skill_tick(), party=[
        PartyMember(character=load_character('escoffier'), artifacts=build()),
        PartyMember(character=load_character('kaeya'), artifacts=build()),
    ])


@pytest.mark.parametrize('count,off_field,recent,kind,bonus', [
    (1, True, True, 'skill', 0),
    (2, True, True, 'skill', .2),
    (3, False, False, 'skill', .2),
    (4, False, False, 'skill', .45),
    (5, False, False, 'skill', .45),
    (4, True, False, 'skill', .7),
    (4, False, True, 'skill', .7),
    (4, True, True, 'skill', .7),
    (4, True, True, 'normal', 0),
    (4, True, True, 'charged', 0),
    (4, True, True, 'plunge', 0),
    (4, True, True, 'burst', 0),
    (4, True, True, None, 0),
])
def test_golden_conditions_and_piece_threshold(count, off_field, recent, kind, bonus):
    state = EquipmentState(effects={'artifact:goldentroupe': GoldenTroupeState(recent_switch=recent)})
    character = load_character('escoffier')
    result = calculate_damage(SimulationRequest(
        character=character, artifacts=build(count=count), off_field=off_field, equipment_state=state,
        skill=Skill(name='test', element='cryo', damage_type=kind, multiplier=100)))
    assert result.breakdown.damage_bonus_multiplier == pytest.approx(1 + .466 + bonus)


def test_switch_is_explicit_and_same_member_does_not_refresh():
    request = golden_request()
    original = request.model_copy(deep=True)
    switched, events = switch_active_member(request, 1)
    assert request == original
    assert switched.active_index == 1
    assert switched.equipment_states[10000015].effect('artifact:goldentroupe').recent_switch
    assert not switched.equipment_states[10000112].effect('artifact:goldentroupe').recent_switch
    assert [(e.source_id, e.operation, e.duration) for e in events] == [
        (10000112, 'clear', None), (10000015, 'refresh', 2)]
    # No automatic timeout; the caller explicitly clears the incoming window.
    switched.equipment_states[10000015].effect('artifact:goldentroupe').recent_switch = False
    same, events = switch_active_member(switched, 1)
    assert events == []
    assert not same.equipment_states[10000015].effect('artifact:goldentroupe').recent_switch
    returned, events = switch_active_member(same, 0)
    assert returned.equipment_states[10000112].effect('artifact:goldentroupe').recent_switch
    result = calculate_action(returned)
    assert result.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(2.166)
    assert '黄金剧团后台/登场2秒内' in result.buff_log[0]
    returned.equipment_states[10000112].effect('artifact:goldentroupe').recent_switch = False
    expired = calculate_action(returned)
    assert expired.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.916)
    assert '黄金剧团后台/登场2秒内' not in expired.buff_log[0]


@pytest.mark.parametrize('index', [-1, 2, True, 1.0])
def test_switch_rejects_invalid_member(index):
    with pytest.raises(ValueError, match='Active index'):
        switch_active_member(golden_request(), index)


def test_switch_preserves_character_stance_constraint():
    request = ActionRequest(action=Skill(name='test', element='cryo', multiplier=100), party=[
        PartyMember(character=load_character('skirk')), PartyMember(character=load_character('kaeya'))],
        character_states={10000114: SkirkState(stance='flash', subtlety=45)})
    with pytest.raises(ValueError, match='End Skirk flash stance'):
        switch_active_member(request, 1)


def test_repeated_collection_and_event_dispatch_are_pure():
    request = golden_request()
    request.party[0].weapon = load_weapon('香韵奏者')
    request.action = escoffier.cast_burst()
    before = request.model_copy(deep=True)
    member = request.party[0]
    first = collect_buffs(member.character, weapon=member.weapon, artifacts=member.artifacts,
                          off_field=True, damage_type='skill')
    second = collect_buffs(member.character, weapon=member.weapon, artifacts=member.artifacts,
                           off_field=True, damage_type='skill')
    assert first == second
    first[0].name = 'caller changed this result'
    assert first != second
    result = calculate_action(request)
    healing_changes = after_healing(request, result.healings)
    assert len(healing_changes.applied_effects) == 2
    assert on_cast(request).state_changes == []
    assert len(on_switch(request, 1).state_changes) == 2
    assert request == before


def test_azurelight_and_finale_changes_merge_without_crossing_owners():
    weapon = load_weapon('azurelight')
    request = ActionRequest(action=Skill(name='explicit cast', element='cryo', multiplier=100, damage_type='skill'),
        cast_type='skill', party=[
            PartyMember(character=load_character('kaeya'), weapon=weapon, artifacts=build('finaleofthedeepgalleries')),
            PartyMember(character=load_character('skirk'), weapon=weapon, artifacts=build('finaleofthedeepgalleries')),
        ], equipment_states={10000015: EquipmentState(energy=0), 10000114: EquipmentState()})
    before = request.model_copy(deep=True)
    changes = on_cast(request)
    assert request == before  # Dispatch only describes an activation.
    assert changes.state_changes[0].state == AzurelightState(active=True)
    result = calculate_action(request)
    assert result.equipment_states[10000015].effect('weapon:azurelight').active
    assert not result.equipment_states[10000114].effect('weapon:azurelight').active
    next_request = apply_action_result(request, result)
    next_request.action = Skill(name='normal', element='cryo', multiplier=100, damage_type='normal')
    result = calculate_action(next_request)
    assert result.equipment_states[10000015].effect('weapon:azurelight').active
    assert result.equipment_states[10000015].effect('artifact:finaleofthedeepgalleries').burst_blocked
    assert result.equipment_states[10000015].energy == 0
    assert result.equipment_states[10000114] == EquipmentState(effects={'weapon:azurelight': AzurelightState()})
    # Applying a description copies its state; it never shares the handler's object.
    apply_equipment_changes(next_request, changes, ActionEffects())
    next_request.equipment_states[10000015].effect('weapon:azurelight').active = False
    assert changes.state_changes[0].state.active
    assert request == before


def test_typed_state_round_trip_and_no_shared_defaults():
    state = EquipmentState(energy=0, effects={
        'weapon:azurelight': AzurelightState(active=True),
        'artifact:finaleofthedeepgalleries': FinaleState(burst_blocked=True)})
    assert state.effect('weapon:azurelight') == AzurelightState(active=True)
    assert state.effect('artifact:finaleofthedeepgalleries') == FinaleState(burst_blocked=True)
    assert EquipmentState.model_validate_json(state.model_dump_json()) == state
    state.effect('weapon:azurelight').active = False
    assert not EquipmentState().effect('artifact:finaleofthedeepgalleries').burst_blocked
    with pytest.raises(ValueError):
        EquipmentState(effects={'weapon:azurelight': FinaleState()})


def test_finale_does_not_require_energy_for_irrelevant_damage():
    result = calculate_damage(SimulationRequest(character=load_character('kaeya'),
        artifacts=build('finaleofthedeepgalleries'),
        skill=Skill(name='skill', element='cryo', damage_type='skill', multiplier=100)))
    assert result.breakdown.damage_bonus_multiplier == pytest.approx(1 + .466 + .15)


def test_every_supported_equipment_has_a_registered_handler():
    from gi_simulator.data.weapons import WEAPONS
    from gi_simulator.data.artifacts import ARTIFACT_SETS
    assert set(WEAPON_EFFECTS) == set(WEAPONS)
    assert set(ARTIFACT_EFFECTS) == set(ARTIFACT_SETS)
