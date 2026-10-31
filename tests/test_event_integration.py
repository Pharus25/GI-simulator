from gi_simulator import CharacterHooks, CharacterRegistration
from gi_simulator.extensions.registry import characters
"""Shared reaction types, registry hooks, energy reporting and import compatibility."""
from types import SimpleNamespace
import pytest
from pydantic import TypeAdapter, ValidationError
from enka.enums.gi import Element
from gi_simulator import (
    ActionRequest, PartyMember, SimulationRequest, Skill, Reaction, ReactionEvent,
    EquipmentState, StateEvent, EnergyEvent, VortexEvent, StellarDamageEvent,
    StellarModifier, HealthChange, EscoffierState, FurinaTriggers,
    load_character, calculate_action, apply_action_result, initialize_health,
    apply_health_changes, record_combat_events,
)
from gi_simulator.skills import character_skills, escoffier, furina
from gi_simulator.models.actions import ActionEffects
from enka_helpers import make_character


@pytest.mark.parametrize('value', ['freeze', Reaction.FREEZE])
def test_shared_reaction_and_json_compatibility(value):
    event = ReactionEvent(source_id=1, reaction=value, elements=['hydro', 'cryo'])
    assert event.reaction is Reaction.FREEZE
    assert event.model_dump(mode='json')['reaction'] == 'freeze'
    from gi_simulator.models.events import CombatEvent
    assert TypeAdapter(CombatEvent).validate_json(event.model_dump_json()) == event
    with pytest.raises(ValidationError, match='Elements do not match'):
        ReactionEvent(source_id=1, reaction=Reaction.FREEZE, elements=['pyro', 'cryo'])


@pytest.mark.parametrize('reaction', [r for r in Reaction if r not in (Reaction.VAPORIZE, Reaction.MELT)])
def test_event_only_reactions_are_rejected_by_both_damage_requests(reaction):
    character = make_character()
    skill = Skill(name='hit', element='pyro', multiplier=100)
    with pytest.raises(ValidationError):
        SimulationRequest(character=character, skill=skill, reaction=reaction)
    with pytest.raises(ValidationError):
        ActionRequest(action=skill, party=[PartyMember(character=character)], reaction=reaction)


def test_amplifying_strings_still_normalize_to_the_shared_enum():
    req = SimulationRequest(character=make_character(),
        skill=Skill(name='hit', element='pyro', multiplier=100), reaction='vaporize')
    assert req.reaction is Reaction.VAPORIZE


def test_public_exports_match_canonical_models():
    from gi_simulator import HitContext
    from gi_simulator.models import HitContext as ModelHitContext
    from gi_simulator.models.actions import HitContext as CanonicalHitContext
    from gi_simulator.models.events import StateEvent as CanonicalStateEvent, EnergyEvent as CanonicalEnergyEvent
    from gi_simulator.skills.vodyanitsa.models import VortexEvent as Vortex, StellarDamageEvent as Damage, StellarModifier as Modifier
    assert StateEvent is CanonicalStateEvent
    assert EnergyEvent is CanonicalEnergyEvent
    assert HitContext is CanonicalHitContext is ModelHitContext
    assert (VortexEvent, StellarDamageEvent, StellarModifier) == (Vortex, Damage, Modifier)


def test_hit_context_wire_format_survives_relocation():
    from gi_simulator.models.actions import HitContext
    from gi_simulator import HitContext as PublicHitContext
    payload = '[{"hit": false, "character_inputs": {"10000114": {"wither_ready": true}}}, {"critical": true, "equipment_inputs": {"10000114": {"weapon:favoniussword": {"ready": true, "proc": false}}}}]'
    contexts = TypeAdapter(list[PublicHitContext]).validate_json(payload)
    req = ActionRequest(action=Skill(name='hit', element='pyro', multiplier=100),
                        party=[PartyMember(character=load_character('skirk'), weapon=__import__('gi_simulator').load_weapon('favoniussword'))], hit_contexts=contexts)
    assert all(type(context) is HitContext for context in req.hit_contexts)
    assert not contexts[0].hit and contexts[0].character_inputs[10000114].wither_ready
    assert contexts[1].critical and contexts[1].equipment_inputs[10000114]['weapon:favoniussword'].proc is False
    assert TypeAdapter(list[HitContext]).validate_json(TypeAdapter(list[PublicHitContext]).dump_json(contexts)) == contexts


def test_registry_extension_receives_events_and_settled_health_batches(monkeypatch):
    calls = []

    def initialize(request):
        request.equipment_states.setdefault(1, EquipmentState(energy=10))

    def on_event(request, event, effects):
        calls.append(('reaction', event.reaction))
        effects.state_events.append(StateEvent(source_id=1, key='extension', operation='activate'))

    def on_health_events(request, events, effects):
        # Every target has already been settled before the observer is called.
        assert all(request.health_states[e.target_id].current == e.after for e in events)
        calls.append(('health', len(events)))
        effects.state_events.append(StateEvent(source_id=1, key='health_batch', operation='refresh', amount=len(events)))

    hooks = CharacterHooks(initialize=initialize, on_event=on_event, on_health_events=on_health_events)
    monkeypatch.setitem(characters(), 'extension', CharacterRegistration('extension', 1, hooks_loader=lambda: hooks))
    monkeypatch.setitem(characters(), 'absent', CharacterRegistration('absent', 999, hooks_loader=lambda: pytest.fail('Absent member was dispatched')))
    a, b = make_character(), make_character()
    b.id = 2
    req = ActionRequest(action=Skill(name='unused', element='pyro', multiplier=100),
                        party=[PartyMember(character=a), PartyMember(character=b)])
    original = req.model_copy(deep=True)
    result = record_combat_events(req, [ReactionEvent(source_id=1, reaction='freeze', elements=['hydro', 'cryo'])])
    assert calls == [('reaction', Reaction.FREEZE)]
    assert req == original and not result.damages
    assert result.equipment_states[1].energy == 10
    assert any('extension' in line for line in result.buff_log)
    req = initialize_health(req)
    updated, events, effects = apply_health_changes(req, [
        HealthChange(source_id=1, target_id=i, amount=-100, reason='damage') for i in (1, 2)])
    assert calls[-1] == ('health', 2) and len(events) == 2
    assert effects.state_events[0].key == 'health_batch'
    assert req.health_states[1].current == 1000 and updated.health_states[1].current == 900


@pytest.mark.parametrize('mode,kind', [('triggered', 'direct_energy'), ('expected', 'expected_energy')])
def test_escoffier_energy_uses_one_event_with_compatible_summary(mode, kind):
    req = ActionRequest(action=escoffier.recovery_tick(),
        party=[PartyMember(character=load_character('escoffier'), constellation=4)],
        character_states={10000112: EscoffierState(c4_remaining=7, c4_mode=mode)},
        equipment_states={10000112: EquipmentState(energy=30)})
    result = calculate_action(req)
    assert len(result.energy_events) == 1
    event = result.energy_events[0]
    assert event.kind == kind and not event.applied
    summary = result.character_reports.get(10000112).energy_restored if mode == 'triggered' else result.character_reports.get(10000112).expected_energy
    assert summary == event.amount
    carried = apply_action_result(req, result)
    assert carried.equipment_states[10000112].energy == 30
    assert any(kind in line for line in result.buff_log)


def test_furina_already_applied_energy_cannot_be_counted_twice():
    req = ActionRequest(action=furina.cast_skill(), party=[
        PartyMember(character=load_character('furina'), constellation=4)],
        equipment_states={10000089: EquipmentState(energy=59)})
    req = initialize_health(req)
    req = apply_action_result(req, calculate_action(req))
    req.action = furina.cast_usher()
    req.character_inputs = {10000089: FurinaTriggers(c4_ready=True)}
    result = calculate_action(req)
    assert len(result.energy_events) == 1
    event = result.energy_events[0]
    assert event.kind == 'direct_energy' and event.amount == 1 and event.applied
    carried = apply_action_result(req, result)
    assert carried.equipment_states[10000089].energy == 60
    assert req.equipment_states[10000089].energy == 59
    req.equipment_states[10000089].energy = 60
    assert not calculate_action(req).energy_events


@pytest.mark.parametrize('fields', [
    dict(kind='expected_energy', target_id=1, applied=True),
    dict(kind='particles', element='neutral', applied=True),
    dict(kind='direct_energy'),
])
def test_energy_kinds_reject_ambiguous_settlement(fields):
    with pytest.raises(ValidationError):
        EnergyEvent(source_id=1, amount=2, reason='test', **fields)


def test_event_logging_includes_every_source_and_labels_new_effects():
    from gi_simulator.engine.action_log import event_log
    from gi_simulator.engine.events import event_log as old_event_log
    from gi_simulator import AppliedEffect, Buff
    effects = ActionEffects(state_events=[
        StateEvent(source_id=1, key='unregistered.future_state', operation='consume', amount=1)],
        applied_effects=[AppliedEffect(source_id=1, effect_id='future', target='member', target_index=0,
                                      buff=Buff(name='future buff', damage_bonus=20))])
    assert old_event_log is event_log
    lines = event_log(effects)
    assert any('unregistered.future_state' in line for line in lines)
    assert any(line.startswith('新增效果') and 'future buff' in line for line in lines)
