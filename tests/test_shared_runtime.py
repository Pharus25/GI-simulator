"""Behavioral regression coverage for shared snapshots and character hooks."""
from gi_simulator import CharacterHooks, CharacterRegistration
from gi_simulator.extensions.registry import characters
from gi_simulator import CharacterStates
from types import SimpleNamespace

import pytest

from enka_helpers import make_character
from gi_simulator import (
    ActionRequest, Buff, EscoffierState, Healing, PartyMember, Skill, SkillAction,
    apply_action_result, calculate_action, switch_active_member,
)
from gi_simulator.engine.stats import resolve_combat_stats, resolve_stats, sum_buffs
from gi_simulator.models.actions import ActionEffects, AppliedEffect, HealingEffect
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent


def test_shared_snapshot_collects_equipment_once_and_copies_used_buffs(monkeypatch):
    import gi_simulator.equipment as equipment
    calls = []
    passive = Buff(name='passive', attack_percent=20)

    def collect(character, **kwargs):
        calls.append(character.id)
        return [passive]

    monkeypatch.setattr(equipment, 'collect_buffs', collect)
    ordinary = Buff(name='ordinary', flat_attack=10)
    scoped = Buff(name='skill only', attack_percent=50, damage_types=['skill'])
    snapshot = resolve_combat_stats(make_character(), [ordinary, scoped])
    expected = resolve_stats(make_character(), sum_buffs([ordinary, passive]))
    assert snapshot.stats == expected
    assert calls == [1]
    assert [b.name for b in snapshot.buffs] == ['ordinary', 'passive']
    passive.attack_percent = 1
    ordinary.flat_attack = 999
    assert snapshot.buffs[0].flat_attack == 10
    assert snapshot.totals['attack_percent'] == .2


def test_escoffier_state_json_roundtrip():
    from gi_simulator import load_character, CharacterState
    from pydantic import TypeAdapter
    request = ActionRequest(
        action=Skill(name='hit', multiplier=100, element='cryo'),
        party=[PartyMember(character=load_character('escoffier'))],
        character_states={10000112: EscoffierState(c2_stacks=4, c6_ready=True)})
    assert request.character_states[10000112] == EscoffierState(c2_stacks=4, c6_ready=True)
    adapter = TypeAdapter(CharacterStates)
    assert adapter.validate_json(adapter.dump_json(request.character_states)) == request.character_states


@pytest.mark.parametrize('reverse', [False, True])
def test_registered_character_composes_hits_healing_and_switch_without_engine_edits(monkeypatch, reverse):
    calls = []
    skill = Skill(name='hit', multiplier=100, element='cryo')

    def build_effects(request):
        return ActionEffects(damages=[skill, skill], healings=[HealingEffect(
            target='party', healing=Healing(name='heal', multiplier=100))])

    def prepare_action(request, effects):
        calls.append('prepare')

    def before_first(request, resolution, context, effects):
        calls.append('first')
        resolution.talent_multiplier *= 2
        resolution.additive_base_damage += 10

    def before_second(request, resolution, context, effects):
        calls.append('second')
        assert resolution.talent_multiplier == 2
        resolution.talent_multiplier *= 3
        resolution.additive_base_damage += 20

    def after_hit(request, resolution, context, effects, health_events):
        calls.append('after')
        effects.applied_effects.append(AppliedEffect(source_id=1, effect_id='late',
            target='member', target_index=0, buff=Buff(name='late', flat_attack=50)))

    def prepare_healing(request, phase, effects):
        phase.snapshots[1] = 'pre-heal'

    def modify_healing(request, phase, healing, target_index, effects):
        assert phase.snapshots[1] == 'pre-heal'
        healing.amount *= 1.5

    def after_healing(request, phase, effects):
        # Editing a buff after calculation must not alter the logged snapshot.
        request.party[0].buffs[0].buff.flat_attack = 999
        calls.append('healed')

    def validate_switch(request, index):
        raise ValueError('extension prevents switch')

    first = CharacterHooks(order={'before_hit': 10}, prepare_action=prepare_action,
        before_hit=before_first, after_hit=after_hit, prepare_healing=prepare_healing,
        modify_healing=modify_healing, after_healing=after_healing, validate_switch=validate_switch)
    second = CharacterHooks(order={'before_hit': 20}, before_hit=before_second)
    modules = [('extension_one', SimpleNamespace(CHARACTER_ID=1, combat_hooks=lambda: first,
        build_effects=build_effects)), ('extension_two', SimpleNamespace(CHARACTER_ID=2,
        combat_hooks=lambda: second))]
    for key, module in reversed(modules) if reverse else modules:
        monkeypatch.setitem(characters(), key, CharacterRegistration(key, module.CHARACTER_ID, action_loader=getattr(module, "build_effects", None), hooks_loader=module.combat_hooks))
    a, b = make_character(), make_character()
    b.id = 2
    request = ActionRequest(action=SkillAction(character_key='extension_one', character_id=1, key='cast'),
                            party=[PartyMember(character=a), PartyMember(character=b)])
    original = request.model_copy(deep=True)
    result = calculate_action(request)
    assert request == original
    assert calls == ['prepare', 'first', 'second', 'after', 'first', 'second', 'after', 'healed']
    assert result.damages[0].breakdown.talent_multiplier == 6
    assert result.damages[0].breakdown.additive_base_damage == 30
    assert result.damages[1].breakdown.scaling_stat_value == result.damages[0].breakdown.scaling_stat_value + 50
    healing_lines = [line for line in result.buff_log if line.startswith('治疗')]
    assert len(healing_lines) == 2
    assert all('flat_attack=50' in line and '999' not in line and '×1.5' in line for line in healing_lines)
    assert 'context' not in (result.model_dump().get('constellations') or {})
    carried = apply_action_result(request, result)
    with pytest.raises(ValueError, match='extension prevents switch'):
        switch_active_member(carried, 1)


def test_fixed_component_does_not_gain_talent_levels():
    definition = CharacterDefinition('example', 1, {'fixed': DamageComponent(
        None, None, 'cryo', fixed_multiplier=500, name='fixed')})
    skill = definition.damage('fixed', 15)
    assert definition.resolve_skill(skill, make_character(), 6) == skill
    assert definition.effective_level(skill, make_character(), 6) is None
    assert definition.talent_level('combat2', 10, 6, 'base', team_bonus=1) == 14
    assert definition.talent_level('combat2', 14, 6, 'final', team_bonus=1) == 14


@pytest.mark.parametrize('level,mode,expected', [(10, 'base', 12), (14, 'base', 15), (10, 'final', 10)])
def test_party_talent_bonus_matches_single_hit_and_action(monkeypatch, level, mode, expected):
    from gi_simulator import load_character, register_character
    from gi_simulator.skills.escoffier import actions as escoffier
    import gi_simulator.extensions.registry as registry
    monkeypatch.setattr(registry, 'CHARACTERS', dict(registry.characters()))
    register_character(CharacterRegistration('bonus_provider', 10000005,
        hooks_loader=lambda: CharacterHooks(skill_level_bonuses=lambda request: [2])))
    party = [PartyMember(character=load_character('escoffier'), constellation=0),
             PartyMember(character=load_character('aether'), constellation=0)]
    results = [calculate_action(ActionRequest(action=action, party=party)).damages[0]
               for action in (escoffier.skill_initial(level=level, level_mode=mode),
                              escoffier.cast_skill(level=level, level_mode=mode))]
    assert [result.breakdown.effective_talent_level for result in results] == [expected, expected]
    assert results[0].breakdown.skill_multiplier == results[1].breakdown.skill_multiplier
