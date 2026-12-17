"""Extensions exercise public registration without editing an engine schema."""
from copy import deepcopy
from pathlib import Path
import json
import subprocess
import sys

import pytest
from pydantic import Field, TypeAdapter, ValidationError

from gi_simulator import (
    ActionRequest, PartyMember, Skill, SkillAction, Buff, HitContext, HealthChange,
    CharacterRegistration, CharacterHooks, CharacterStates, CharacterInputs,
    CharacterHitInputs, CharacterReports, EquipmentRegistration, WeaponMetadata,
    EquipmentState, EquipmentInputs, EquipmentHitInputs, register_character,
    register_equipment, load_character, load_weapon, artifacts_from_stats,
    calculate_action, calculate_damage, SimulationRequest, apply_action_result,
    initialize_health, apply_health_changes,
)
from gi_simulator.models.base import StrictModel
from gi_simulator.models.actions import ActionEffects, AppliedEffect, HealingEffect
from gi_simulator.models.healing import Healing
from gi_simulator.equipment.types import EquipmentEffect, EquipmentEffects, StateChange, InputChange
from gi_simulator.extensions.registry import characters, equipment
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

ID = 10000005  # Aether's base data, with a test-only handwritten implementation.
WEAPON = 'weapon:testweapon'
ARTIFACT = 'artifact:testartifact'


class RoleState(StrictModel):
    hits: int = Field(default=0, ge=0)


class RoleInput(StrictModel):
    ready: bool = False


class RoleHitInput(StrictModel):
    confirmed: bool = False


class RoleReport(StrictModel):
    observations: int = 0


class EffectState(StrictModel):
    charges: int = Field(default=0, ge=0)


class EffectInput(StrictModel):
    ready: bool = True


@pytest.fixture
def extension(monkeypatch):
    import gi_simulator.extensions.registry as registry
    # Isolation retains built-in registrations while exercising register_* itself.
    monkeypatch.setattr(registry, 'CHARACTERS', dict(characters()))
    monkeypatch.setattr(registry, 'EQUIPMENT', dict(equipment()))
    calls = []
    definition = CharacterDefinition('testrole', ID, {'hit': DamageComponent(
        None, None, 'cryo', damage_type='skill', fixed_multiplier=100, name='test hit')})

    def initialize(request):
        request.character_states.setdefault(ID, RoleState())

    def build(request):
        return ActionEffects(damages=[definition.damage('hit')] * 3,
            healings=[HealingEffect(target='party', healing=Healing(name='test heal', multiplier=100))])

    def observe_damage(request, event, effects):
        state = request.character_states[ID]
        state.hits += 1
        effects.character_reports.setdefault(ID, RoleReport()).observations += 1
        calls.append(('role.damage', event.hit_index, event.critical, event.result.expected))
        # The source result and other observers must retain their own copies.
        event.result.expected = 999999

    def observe_healing(request, event, effects):
        calls.append(('role.healing', len(event.healings), event.health_events is None))

    def observe_health(request, events, effects):
        assert all(request.health_states[e.target_id].current == e.after for e in events)
        calls.append(('role.health', len(events)))

    hooks = CharacterHooks(initialize=initialize, on_party_damage=observe_damage,
                           on_party_healing=observe_healing, on_health_events=observe_health)
    registration = CharacterRegistration('testrole', ID, action_loader=build,
        definition_loader=lambda: definition, hooks_loader=lambda: hooks, state_model=RoleState,
        input_model=RoleInput, hit_input_model=RoleHitInput, report_model=RoleReport)
    register_character(registration)

    class Weapon(EquipmentEffect):
        def collect_buffs(self, context):
            return [Buff(name='registered passive', flat_attack=context.state.effect(WEAPON).charges * 10)]

        def on_party_damage(self, context, request, event):
            owner = context.character.id
            calls.append(('weapon.damage', owner, event.hit_index, event.result.expected))
            inputs = request.equipment_inputs.get(owner, {}).get(WEAPON, EffectInput())
            if not inputs.ready:
                return EquipmentEffects()
            state = context.state.effect(WEAPON)
            state.charges += 1
            return EquipmentEffects(state_changes=[StateChange(owner, WEAPON, state)],
                input_changes=[InputChange(owner, WEAPON, EffectInput(ready=False))])

        def on_party_healing(self, context, request, event):
            calls.append(('weapon.healing', context.character.id, len(event.healings)))
            return EquipmentEffects()

        def on_health_events(self, context, request, events):
            calls.append(('weapon.health', context.character.id, len(events)))
            return EquipmentEffects()

    class Artifact(EquipmentEffect):
        def on_health_events(self, context, request, events):
            calls.append(('artifact.health', context.character.id, len(events)))
            state = context.state.effect(ARTIFACT)
            state.charges += 1
            return EquipmentEffects(state_changes=[StateChange(context.character.id, ARTIFACT, state)])

        def on_party_healing(self, context, request, event):
            calls.append(('artifact.healing', context.character.id, len(event.healings)))
            return EquipmentEffects(applied_effects=[AppliedEffect(effect_id='healed',
                source_id=context.character.id, target='member', target_index=0,
                buff=Buff(name='next action only', flat_attack=100))])

    from gi_simulator.data import weapons as weapon_data, artifacts as artifact_data
    read_weapon, read_artifact = weapon_data.read_json, artifact_data.read_json
    fixtures = Path(__file__).parent / 'fixtures'
    meta = json.loads((fixtures / 'weapons/ChineseSimplified/weapons/favoniussword.json').read_text(encoding='utf-8'))
    meta.update(id=11999, name='Test weapon')
    records = json.loads((fixtures / 'weapons/stats/weapons.json').read_text(encoding='utf-8'))
    records['testweapon'] = records['favoniussword']
    set_meta = json.loads((fixtures / 'goldentroupe.json').read_text(encoding='utf-8'))
    set_meta.update(id=15999, name='Test artifact')

    def weapon_read(path, directory=None):
        if path == 'ChineseSimplified/weapons/testweapon.json':
            return deepcopy(meta)
        if path == 'stats/weapons.json':
            return deepcopy(records)
        return read_weapon(path, directory)

    def artifact_read(path, directory=None):
        return deepcopy(set_meta) if path == 'ChineseSimplified/artifacts/testartifact.json' else read_artifact(path, directory)

    monkeypatch.setattr(weapon_data, 'read_json', weapon_read)
    monkeypatch.setattr(artifact_data, 'read_json', artifact_read)

    def validate_passive(entry, rank):
        calls.append(('validate', rank))
        if entry['values'][0] != f'{50 + 10 * rank}%':
            raise ValueError('test passive changed')
        return [rank]

    register_equipment(EquipmentRegistration('weapon', 'testweapon', 11999,
        effect_loader=Weapon, state_model=EffectState, input_model=EffectInput,
        hit_input_model=EffectInput, metadata=WeaponMetadata('Test weapon', 'WEAPON_SWORD_ONE_HAND',
        'FIGHT_PROP_CHARGE_EFFICIENCY', 4), passive_validator=validate_passive,
        summary_builder=lambda ranks: {'rank': ranks[0]}))
    register_equipment(EquipmentRegistration('artifact', 'testartifact', 15999,
        effect_loader=Artifact, state_model=EffectState, min_pieces=4,
        artifact_rules_loader=lambda: {'id': 15999, 'automatic': (), 'manual': ()}))
    weapon = load_weapon('Test weapon')
    artifacts = artifacts_from_stats(main_stats=dict(sands='hp_percent', goblet='hp_percent', circlet='hp_percent'),
                                     substats={}, sets={'testartifact': 4})
    request = ActionRequest(action=SkillAction(character_key='testrole', character_id=ID, key='cast'),
        party=[PartyMember(character=load_character('aether'), weapon=weapon),
               PartyMember(character=load_character('xingqiu'), weapon=weapon, artifacts=artifacts)],
        active_index=0, character_inputs={ID: RoleInput(ready=True)},
        equipment_inputs={owner: {WEAPON: EffectInput()} for owner in (ID, 10000025)},
        hit_contexts=[HitContext(hit=True, critical=True, character_inputs={ID: RoleHitInput(confirmed=True)}, equipment_inputs={ID: {WEAPON: EffectInput()}}),
                      HitContext(hit=False), HitContext(hit=True)])
    return request, calls, registration


def test_late_registration_states_inputs_reports_and_notifications(extension):
    request, calls, _ = extension
    original = request.model_copy(deep=True)
    calls.clear()
    result = calculate_action(request)
    assert request == original
    assert [x[1] for x in calls if x[0] == 'role.damage'] == [0, 2]
    assert [x[2] for x in calls if x[0] == 'role.damage'] == [True, False]
    assert all(x[3] != 999999 for x in calls if x[0] == 'weapon.damage')
    assert result.character_states[ID].hits == 2
    assert result.character_reports[ID].observations == 2
    assert result.damages[1].breakdown.scaling_stat_value == pytest.approx(result.damages[0].breakdown.scaling_stat_value + 10)
    assert all(result.equipment_states[owner].effects[WEAPON].charges == 1 for owner in (ID, 10000025))
    assert ('role.healing', 2, True) in calls
    assert ('weapon.healing', 10000025, 2) in calls
    assert ('artifact.healing', 10000025, 2) in calls
    assert result.healings[0].healing.scaling_stat_value == result.damages[-1].breakdown.scaling_stat_value
    carried = apply_action_result(request, result)
    from gi_simulator.engine.member_stats import resolve_member_stats
    assert resolve_member_stats(carried, 0)['attack'] == pytest.approx(result.damages[-1].breakdown.scaling_stat_value + 100)
    assert carried.character_inputs == carried.equipment_inputs == {}
    assert carried.hit_contexts is None
    carried.equipment_states[ID].effects[WEAPON].charges = 3
    assert carried.equipment_states[10000025].effects[WEAPON].charges == 1
    for schema, value in [(CharacterStates, result.character_states), (CharacterReports, result.character_reports),
                          (CharacterInputs, request.character_inputs), (EquipmentInputs, request.equipment_inputs),
                          (CharacterHitInputs, request.hit_contexts[0].character_inputs),
                          (EquipmentHitInputs, request.hit_contexts[0].equipment_inputs)]:
        adapter = TypeAdapter(schema)
        assert adapter.validate_json(adapter.dump_json(value)) == value
    state = result.equipment_states[ID]
    assert EquipmentState.model_validate_json(state.model_dump_json()) == state


def test_health_batch_observers_include_backstage_artifacts(extension):
    request, calls, _ = extension
    request = initialize_health(request, {ID: .5, 10000025: .5})
    calls.clear()
    updated, events, effects = apply_health_changes(request, [
        HealthChange(source_id=ID, target_id=owner, amount=-10, reason='damage') for owner in (ID, 10000025)])
    relevant = [x for x in calls if x[0].endswith('.health')]
    assert relevant == [('role.health', 2), ('weapon.health', ID, 2),
                        ('weapon.health', 10000025, 2), ('artifact.health', 10000025, 2)]
    assert updated.equipment_states[10000025].effects[ARTIFACT].charges == 1
    assert 10000025 not in request.equipment_states
    calls.clear()
    result = calculate_action(request)
    assert ('role.healing', 2, False) in calls
    assert sum(e.reason == 'healing' for e in result.health_events) == 2
    assert all(e.overflow >= 0 for e in result.health_events)


def test_registry_validation_and_pure_calculators(extension):
    request, calls, registration = extension
    with pytest.raises(ValueError, match='Duplicate'):
        register_character(registration)
    with pytest.raises(ValueError, match='Duplicate'):
        register_equipment(equipment()[WEAPON])
    for schema, payload in [
        (CharacterStates, {9999999: {}}), (CharacterStates, {ID: RoleInput()}),
        (CharacterInputs, {ID: {'unexpected': True}}), (CharacterHitInputs, {ID: RoleInput()}),
        (CharacterStates, {True: {}}), (EquipmentInputs, {ID: {'weapon:missing': {}}})]:
        with pytest.raises(ValidationError):
            TypeAdapter(schema).validate_python(payload)
    with pytest.raises(ValidationError, match='source'):
        ActionRequest(action=request.action, party=[request.party[0]],
                      equipment_inputs={10000025: {WEAPON: EffectInput()}})
    with pytest.raises(ValidationError, match='equipped'):
        ActionRequest(action=request.action, party=[PartyMember(character=request.party[0].character)],
                      equipment_inputs={ID: {WEAPON: EffectInput()}})
    calls.clear()
    calculate_damage(SimulationRequest(character=request.party[0].character,
        skill=Skill(name='pure', multiplier=100, element='cryo'), weapon=request.party[0].weapon))
    assert not any(x[0].endswith('.damage') for x in calls)
    assert load_weapon('Test weapon').to_display_dict()['passive']['rank'] == 1


def test_zero_damage_still_notifies_but_misses_do_not(extension):
    request, calls, _ = extension
    from dataclasses import replace
    characters()['testrole'] = replace(characters()['testrole'], action_loader=lambda request:
        ActionEffects(damages=[Skill(name='zero', multiplier=0, element='cryo')] * 3))
    calls.clear()
    result = calculate_action(request)
    assert len(result.damages) == 2 and all(d.expected == 0 for d in result.damages)
    assert [x[1] for x in calls if x[0] == 'role.damage'] == [0, 2]
    assert not any(x[0].endswith('.healing') for x in calls)


def test_import_and_registration_do_not_read_assets():
    code = '''
from pathlib import Path
original = Path.read_text
def forbidden(path, *args, **kwargs):
    if path.suffix == '.json' or 'assets' in path.parts:
        raise AssertionError('Import read an asset')
    return original(path, *args, **kwargs)
Path.read_text = forbidden
import gi_simulator
from gi_simulator.battle.timing import load_battle_timings
assert load_battle_timings.cache_info().currsize == 0
from gi_simulator.extensions.registry import characters, equipment
assert len(characters()) >= 4 and len(equipment()) >= 9
'''
    completed = subprocess.run([sys.executable, '-X', 'utf8', '-c', code], capture_output=True, text=True, timeout=20)
    assert completed.returncode == 0, completed.stderr


@pytest.mark.parametrize('main_stat,field', [
    ('FIGHT_PROP_ATTACK_PERCENT', 'attack'),
    ('FIGHT_PROP_DEFENSE_PERCENT', 'defense'),
    ('FIGHT_PROP_ELEMENT_MASTERY', 'elemental_mastery'),
    ('FIGHT_PROP_PHYSICAL_ADD_HURT', 'physical_damage_bonus'),
])
def test_registered_weapon_secondary_stats(extension, monkeypatch, main_stat, field):
    from dataclasses import replace
    from gi_simulator.data import weapons as data
    from gi_simulator.equipment.weapons.builds import weapon_stats
    from gi_simulator.engine.stats import resolve_combat_stats
    from enka.enums.gi import FightPropType

    request, _, _ = extension
    registration = equipment()[WEAPON]
    monkeypatch.setitem(equipment(), WEAPON, replace(registration,
        metadata=replace(registration.metadata, main_stat=main_stat)))
    original_read = data.read_json

    def read(path, directory=None):
        value = original_read(path, directory)
        if path == 'ChineseSimplified/weapons/testweapon.json':
            value['mainStatType'] = main_stat
        if path == 'stats/weapons.json':
            value['testweapon']['specialized'] = main_stat
        return value

    monkeypatch.setattr(data, 'read_json', read)
    character = request.party[0].character
    weapon = request.party[0].weapon
    _, attack, specialized, _ = data.weapon_properties('testweapon', 90, 6, 1)
    panel = resolve_combat_stats(character, weapon=weapon).stats
    naked = resolve_combat_stats(character).stats
    if field == 'attack':
        base = character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value
        own = character.stats.get(FightPropType.FIGHT_PROP_ATTACK_PERCENT)  # Aether ascends ATK%
        own = own.value if own else 0
        assert naked[field] == pytest.approx(base * (1 + own))
        assert panel[field] == pytest.approx((base + attack) * (1 + own + specialized))
    elif field == 'defense':
        base = character.stats[FightPropType.FIGHT_PROP_BASE_DEFENSE].value
        assert panel[field] == pytest.approx(naked[field] + base * specialized)
    else:
        assert panel[field] == pytest.approx(naked[field] + specialized)
    if field == 'physical_damage_bonus':
        result = calculate_damage(SimulationRequest(character=character, weapon=weapon,
            skill=Skill(name='physical', multiplier=100, element='none')))
        assert result.breakdown.damage_bonus_multiplier == pytest.approx(1 + specialized)
    summary = weapon.to_display_dict()
    key = {'attack': 'attack_percent', 'defense': 'defense_percent'}.get(field, field)
    assert summary[key] == pytest.approx(specialized if field == 'elemental_mastery' else specialized * 100)


class TimedRoleState(StrictModel):
    stance: str = 'normal'
    active: bool = False
    observations: int = 0
    reactions: int = 0


def test_registered_battle_adapters_use_existing_combat_effects(extension, monkeypatch):
    """A new role and weapon need only registration, not scheduler branches."""
    from dataclasses import replace
    from gi_simulator import BattleRequest, Rotation, ActionCommand, ActionTiming, Wait, Swap, simulate_battle
    from gi_simulator.battle.hooks import BattleAdapter
    from gi_simulator.models.actions import PeriodicEffect, FollowupAction
    from gi_simulator.models.events import StateEvent, ReactionEvent
    from gi_simulator.models.battle import ScheduledEvent
    from gi_simulator.models.enums import Reaction

    request, calls, registration = extension
    factories = []

    def initialize(request):
        request.character_states.setdefault(ID, TimedRoleState())

    def observe(request, event, effects):
        request.character_states[ID].observations += 1

    def build(request):
        state = request.character_states[ID]
        key = request.action.key
        if key == 'enter':
            state.stance = 'alternate'
            state.active = True
            return ActionEffects(
                state_events=[StateEvent(source_id=ID, key='test.active', operation='refresh', duration=.5)],
                periodic_effects=[PeriodicEffect(effect_id='test.pulse', source_id=ID, name='pulse', target='enemy',
                    duration=.8, interval=.25, action=SkillAction(character_key='testrole', character_id=ID, key='tick'))],
                followups=[FollowupAction(source_id=ID, skill=Skill(name='test chained', multiplier=100, element='cryo'), reason='test', phase='after_cast')])
        return ActionEffects(damages=[Skill(name=key, multiplier=100, element='cryo', damage_type='normal')])

    def expire(ctx, key, target):
        if key != 'test.active': return False
        ctx.state.active = False
        ctx.log('test_role_expire')
        return True

    def before_switch(ctx):
        ctx.state.stance = 'normal'

    def role_adapter():
        factories.append('role')
        observations = []
        def reaction(ctx, event):
            if isinstance(event, ReactionEvent):
                observations.append(event)
                ctx.state.reactions += 1
                # An identically named gate in the weapon must not collide.
                ctx.gate('test.gate', 60, inclusive=False)
                ctx.log('test_role_reaction', count=len(observations))
        return BattleAdapter(normal_count=2,
            resolve_action=lambda state, key: 'alternate_' + key if key.startswith('normal_attack') and state.stance == 'alternate' else key,
            expire_state=expire, before_switch=before_switch, on_event=reaction,
            followup_delay=lambda ctx, followup, ordinal: 3 if followup.skill.name == 'test chained' else None)

    def weapon_adapter():
        factories.append('weapon')
        def prepare(ctx, execution):
            # Use the existing input model and effect reducer.
            ctx.world.equipment_inputs.setdefault(ctx.owner, {})[WEAPON] = EffectInput(ready=True)
        def reaction(ctx, event):
            if isinstance(event, ReactionEvent):
                ctx.log('test_weapon_reaction', ready=ctx.ready('test.gate'))
                ctx.schedule(ctx.frame + 5, lambda: setattr(ctx.equipment_state(), 'charges', 0), priority=0)
        return BattleAdapter(prepare_inputs=prepare, on_event=reaction)

    monkeypatch.delitem(characters(), registration.key)
    register_character(replace(registration, action_loader=build, state_model=TimedRoleState,
        hooks_loader=lambda: CharacterHooks(initialize=initialize, on_party_damage=observe),
        battle_adapter_loader=role_adapter))
    weapon_registration = equipment()[WEAPON]
    monkeypatch.delitem(equipment(), WEAPON)
    register_equipment(replace(weapon_registration, battle_adapter_loader=weapon_adapter))
    actor = request.party[0]
    battle_request = BattleRequest(party=[actor, PartyMember(character=load_character('furina'))],
        rotations=[Rotation(steps=[
            ActionCommand(action='enter', timing=ActionTiming(duration_frames=10, hit_frames=[])),
            *[ActionCommand(action='normal', timing=ActionTiming(duration_frames=6, hit_frames=[0])) for _ in range(3)],
            Swap(actor='furina'), Wait(frames=50),
        ])],
        timing_profile={'testrole.tick': ActionTiming(duration_frames=0, hit_frames=[0])},
        external_events=[ScheduledEvent(frame=50, event=ReactionEvent(source_id='furina', reaction=Reaction.FREEZE,
                                                                    elements=['hydro', 'cryo']))])
    before = battle_request.model_copy(deep=True)
    first, second = simulate_battle(battle_request), simulate_battle(battle_request)
    assert first.completed, first.error
    assert first.model_dump() == second.model_dump()
    assert battle_request == before
    assert factories == ['role', 'weapon', 'role', 'weapon']
    actions = [e.details['action'] for e in first.logs if e.kind == 'action_start' and not e.details['background']]
    assert actions == ['enter', 'alternate_normal_attack_1', 'alternate_normal_attack_2', 'alternate_normal_attack_1']
    state = first.final_state['characters'][str(ID)]
    assert state['stance'] == 'normal' and not state['active'] and state['reactions'] == 1
    damage_hits = [e for e in first.logs if e.kind == 'damage']
    assert state['observations'] == len(damage_hits) == 7  # 3 normals + 3 ticks + 1 follow-up
    assert sum(c[0] == 'weapon.damage' for c in calls) == 2 * len(damage_hits)
    assert first.final_state['equipment'][str(ID)]['effects'][WEAPON]['charges'] == 0
    assert [(e.frame, e.details['count']) for e in first.logs if e.kind == 'test_role_reaction'] == [(50, 1)]
    assert [e.details['ready'] for e in first.logs if e.kind == 'test_weapon_reaction'] == [True]
    assert [e.frame for e in first.logs if e.kind == 'test_role_expire'] == [30]
    assert [e.details['hit_frame'] for e in first.logs if e.kind == 'followup'] == [3]


@pytest.mark.parametrize('pieces,expected', [(2, 0), (4, 1)])
def test_battle_only_loads_equipped_active_set_adapters(extension, monkeypatch, pieces, expected):
    from dataclasses import replace
    from gi_simulator import BattleRequest, Rotation, Wait
    from gi_simulator.battle.runtime import Battle
    from gi_simulator.battle.hooks import BattleAdapter

    request, _, _ = extension
    loaded = []
    def adapter():
        loaded.append(True)
        return BattleAdapter()
    registration = equipment()[ARTIFACT]
    monkeypatch.delitem(equipment(), ARTIFACT)
    register_equipment(replace(registration, battle_adapter_loader=adapter))
    assert not loaded  # Registration itself stays lazy.
    artifacts = request.party[1].artifacts.model_copy(deep=True)
    artifacts.sets = {'testartifact': pieces}
    member = request.party[0].model_copy(update={'artifacts': artifacts})
    battle = Battle(BattleRequest(party=[member], rotations=[Rotation(steps=[Wait(frames=1)])]))
    assert battle.run().completed
    assert len(loaded) == expected


def test_arkhe_is_declared_by_the_character_registration():
    from gi_simulator import load_character
    from gi_simulator.equipment.common import has_arkhe

    assert all(has_arkhe(load_character(key)) for key in ('furina', 'lynette', 'clorinde', 'travelerhydro'))
    assert not any(has_arkhe(load_character(key)) for key in ('bennett', 'arlecchino', 'traveleranemo'))
