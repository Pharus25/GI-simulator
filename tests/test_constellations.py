"""Constellation configuration, talent scaling, and explicit trigger accounting."""
import copy
from pathlib import Path

import pytest
from enka.models.gi import Constellation
from pydantic import ValidationError

from gi_simulator import (
    ActionRequest, Buff, EscoffierState, Element, PartyMember, SimulationRequest,
    Skill, Reaction, apply_effects, calculate_action, calculate_damage, load_character,
    load_weapon, artifacts_from_stats,
)
from gi_simulator.engine.effects import active_buffs
from gi_simulator.skills.escoffier import actions as escoffier
from gi_simulator.engine.member_stats import resolve_member_stats


@pytest.fixture(autouse=True)
def constellation_descriptions(monkeypatch):
    from gi_simulator.data.constellations import load_constellations
    from gi_simulator.skills.escoffier import mechanics as escoffier_mechanics
    root = Path(__file__).with_name('fixtures') / 'constellations'
    monkeypatch.setattr(escoffier_mechanics, 'load_constellations',
                        lambda key: load_constellations(key, directory=root))


def request(cons=0, action=None, *, full_party=False, **kwargs):
    party = [PartyMember(character=load_character('escoffier'), constellation=cons)]
    names = ('kaeya', 'barbara', 'xingqiu') if full_party else ('kaeya',)
    party.extend(PartyMember(character=load_character(name)) for name in names)
    return ActionRequest(action=action or escoffier.cast_skill(), party=party, **kwargs)


@pytest.mark.parametrize('value', [-1, 7, True, False, 2.0, 1.5, '3'])
def test_configuration_rejects_non_integer_or_out_of_range(value):
    char = load_character('escoffier')
    with pytest.raises(ValidationError):
        PartyMember(character=char, constellation=value)
    with pytest.raises(ValidationError):
        SimulationRequest(character=char, constellation=value, skill=escoffier.burst())


@pytest.mark.parametrize('cons', range(7))
def test_config_is_per_request_and_supports_other_characters(cons):
    char = load_character('kaeya')
    before = copy.deepcopy(char)
    member = PartyMember(character=char, constellation=cons)
    calculate_damage(SimulationRequest(character=char, constellation=cons,
                                      skill=Skill(name='custom', element='ice', multiplier=100)))
    assert member.constellation == cons and char == before


def test_enka_defaults_and_explicit_constellation_override():
    req = request(None)
    char = req.party[0].character
    zero = calculate_action(req)
    assert zero == calculate_action(request(0))
    char.constellations = [Constellation(id=1120+i, unlocked=i <= 3) for i in range(1, 7)]
    before = copy.deepcopy(req)
    assert calculate_action(req).damages == calculate_action(request(3)).damages
    assert req == before
    req.party[0].constellation = 0
    assert calculate_action(req).damages == zero.damages
    assert char.constellations_unlocked == 3


@pytest.mark.parametrize('factory,cons,expected', [
    (escoffier.skill_initial, 2, 10), (escoffier.skill_initial, 3, 13),
    (escoffier.skill_tick, 6, 13), (escoffier.arkhe, 3, 13),
    (escoffier.burst, 4, 10), (escoffier.burst, 5, 13),
    (escoffier.normal_attack_1, 6, 10),
])
def test_direct_talent_scaling(factory, cons, expected):
    char = load_character('escoffier')
    skill = factory(level=10)
    before = copy.deepcopy(skill)
    actual = calculate_damage(SimulationRequest(character=char, constellation=cons, skill=skill))
    final = calculate_damage(SimulationRequest(character=char, constellation=cons,
        skill=factory(level=expected, level_mode='final')))
    assert actual == final
    assert actual.breakdown.skill_multiplier == factory(level=expected).multiplier
    assert skill == before


def test_talent_cap_manual_skills_and_level_mode_validation():
    char = load_character('escoffier')
    for level in (13, 14, 15):
        result = calculate_damage(SimulationRequest(character=char, constellation=6,
                                                    skill=escoffier.burst(level=level)))
        assert result.breakdown.skill_multiplier == escoffier.burst(level=15).multiplier
    manual = Skill(name='manual', multiplier=500, element='ice', damage_type='skill')
    result = calculate_damage(SimulationRequest(character=char, constellation=6, skill=manual))
    assert result.breakdown.skill_multiplier == 5
    with pytest.raises(ValidationError):
        escoffier.cast_burst(level_mode='invalid')
    with pytest.raises(ValidationError):
        escoffier.burst(level_mode='invalid')


def test_action_healing_and_followup_levels_do_not_double_upgrade():
    burst = calculate_action(request(5, escoffier.cast_burst()))
    final = calculate_action(request(5, escoffier.cast_burst(level=13, level_mode='final')))
    assert burst == final
    assert burst.healings[0].healing.amount > calculate_action(request(4, escoffier.cast_burst())).healings[0].healing.amount
    req = request(3)
    followup = calculate_action(req).periodic_effects[0].action
    assert followup.level == 10 and followup.level_mode == 'base'
    req.action = followup
    result = calculate_action(req)
    assert result.damages[0].breakdown.skill_multiplier == escoffier.skill_tick(level=13).multiplier
    req.action = escoffier.cast_skill(level=13, level_mode='final')
    followup = calculate_action(req).periodic_effects[0].action
    assert followup.level == 13 and followup.level_mode == 'final'


@pytest.mark.parametrize('cast', [escoffier.cast_skill, escoffier.cast_burst])
def test_c1_cast_time_refresh_no_mutation_and_element_filter(cast):
    req = request(1, cast(), full_party=True)
    before = copy.deepcopy(req)
    result = calculate_action(req)
    assert req == before
    assert result.damages[0].effective_crit_damage == pytest.approx(1.1)
    c1 = [e for e in result.applied_effects if e.effect_id == 'escoffier.c1']
    assert len(c1) == 4 and all(e.duration == 15 for e in c1)
    updated = apply_effects(req, c1)
    again = calculate_action(updated)
    assert again.damages == result.damages
    assert all(len(m.buffs) == 1 for m in apply_effects(updated, c1).party)
    for element, cd in [('ice', 1.1), ('water', .5), ('none', .5)]:
        updated.action = Skill(name='test', multiplier=100, element=element)
        updated.caster_index = 1
        assert calculate_action(updated).damages[0].effective_crit_damage == pytest.approx(cd)
    req.hit = False
    missed = calculate_action(req)
    assert not missed.damages
    assert len(missed.applied_effects) == 4


@pytest.mark.parametrize('condition', ['short_party', 'wrong_element', 'low_ascension', 'tick', 'zero'])
def test_c1_conditions(condition):
    req = request(1, full_party=True)
    if condition == 'short_party': req.party.pop()
    if condition == 'wrong_element': req.party[1].character.element = Element.PYRO
    if condition == 'low_ascension': req.party[0].character.ascension = 3
    if condition == 'tick': req.action = escoffier.cast_skill_tick()
    if condition == 'zero': req.party[0].constellation = 0
    assert not any(e.effect_id == 'escoffier.c1' for e in calculate_action(req).applied_effects)


def c2_request(**kwargs):
    return request(2, Skill(name='team hit', element='ice', damage_type='normal', multiplier=200),
        caster_index=1, active_index=1, character_states={10000112: EscoffierState(c2_stacks=5)}, **kwargs)


def test_c2_source_current_attack_recipient_multipliers_and_consumption():
    req = c2_request()
    req.reaction = Reaction.MELT
    req.party[0].buffs = [Buff(name='source', flat_attack=100, damage_bonus=999)]
    req.party[1].buffs = [Buff(name='recipient', damage_bonus=50, crit_damage=20)]
    before = copy.deepcopy(req)
    actual = calculate_action(req)
    assert req == before
    addition = resolve_member_stats(req, 0)['attack'] * 2.4
    manual = calculate_damage(SimulationRequest(character=req.party[1].character, skill=req.action,
        buffs=active_buffs(req.party[1].buffs), additive_base_damage=addition, reaction=Reaction.MELT))
    # A caller-supplied scalar has no character provenance. Compare every
    # numerical result separately, and verify the real hook's source below.
    assert actual.damages[0].model_dump(exclude={'buff_usages'}) == manual.model_dump(exclude={'buff_usages'})
    usage = next(u for u in actual.damages[0].buff_usages if 'additive_base_damage' in u.values)
    assert usage.values == {'additive_base_damage': addition}
    assert usage.origin.owner_id == req.party[0].character.id
    assert usage.recipient_id == req.party[1].character.id
    assert actual.damages[0].breakdown.additive_base_damage == addition
    assert actual.character_reports.get(10000112).c2_consumed == 1 and actual.character_states[10000112].c2_stacks == 4
    req.party[0].buffs.append(Buff(name='changed', flat_attack=200))
    assert calculate_action(req).damages[0].breakdown.additive_base_damage == pytest.approx(addition + 480)


@pytest.mark.parametrize('condition', ['miss', 'source', 'off_field', 'element', 'type', 'empty'])
def test_c2_ineligible_hits_do_not_consume(condition):
    req = c2_request()
    if condition == 'miss': req.hit = False
    if condition == 'source': req.caster_index = req.active_index = 0
    if condition == 'off_field': req.active_index = 0
    if condition == 'element': req.action.element = Element.PYRO
    if condition == 'type': req.action.damage_type = None
    if condition == 'empty': req.character_states[10000112].c2_stacks = 0
    result = calculate_action(req)
    assert result.character_reports.get(10000112).c2_consumed == 0
    assert all(d.breakdown.additive_base_damage == 0 for d in result.damages)


def test_c2_sequential_targets_and_refresh():
    req = c2_request()
    for remaining in (4, 3, 2, 1, 0, 0):
        result = calculate_action(req)
        assert result.character_states[10000112].c2_stacks == remaining
        req.character_states[10000112] = result.character_states[10000112]
    assert result.character_reports.get(10000112).c2_consumed == 0
    req.caster_index = 0
    req.action = escoffier.cast_skill()
    assert calculate_action(req).character_states[10000112].c2_stacks == 5


@pytest.mark.parametrize('mode,factor,consumed,energy,expected', [
    ('none', 1, 0, 0, 0), ('triggered', 2, 1, 2, 0), ('expected', 1.242, 0, 0, .484),
])
def test_c4_modes(mode, factor, consumed, energy, expected):
    req = request(4, escoffier.recovery_tick(), active_index=1,
        character_states={10000112: EscoffierState(c4_remaining=7, c4_mode=mode)})
    before = copy.deepcopy(req)
    result = calculate_action(req)
    base = calculate_action(request(0, escoffier.recovery_tick(), active_index=1))
    assert result.healings[0].healing.amount == pytest.approx(base.healings[0].healing.amount * factor)
    report = result.character_reports.get(10000112)
    assert report.c4_consumed == consumed and result.character_states[10000112].c4_remaining == 7 - consumed
    assert sum(e.amount for e in result.energy_events if e.kind == 'direct_energy') == energy
    assert sum(e.amount for e in result.energy_events if e.kind == 'expected_energy') == pytest.approx(expected)
    assert req == before


def test_c4_duration_limit_probability_and_damage_only_buffs():
    result = calculate_action(request(4, escoffier.cast_burst()))
    assert result.periodic_effects[0].duration == 15
    assert result.character_states[10000112].c4_remaining == 7
    assert result.character_reports.get(10000112).activated_durations == {'c4': 15}
    req = request(4, escoffier.recovery_tick(),
                  character_states={10000112: EscoffierState(c4_remaining=1)})
    for bonus, probability in [(-100, 0), (200, 1)]:
        req.party[0].buffs = [Buff(name='crit', crit_rate=bonus),
            Buff(name='damage only', damage_types=['skill'], crit_rate=1000),
            Buff(name='C1', elemental_crit_damage={'ice': 60})]
        result = calculate_action(req)
        report = result.character_reports.get(10000112)
        assert report.c4_probability == probability
        assert sum(e.amount for e in result.energy_events if e.kind == 'expected_energy') == 2 * probability
    req.character_states[10000112].c4_remaining = 0
    assert not calculate_action(req).energy_events
    req.character_states[10000112].c4_mode = 'triggered'
    with pytest.raises(ValueError, match='remaining'):
        calculate_action(req)
    req.character_states[10000112].c4_remaining = 7
    for remaining in reversed(range(7)):
        result = calculate_action(req)
        assert result.character_states[10000112].c4_remaining == remaining
        req.character_states[10000112] = result.character_states[10000112]
    with pytest.raises(ValueError, match='remaining'):
        calculate_action(req)


def test_c6_fixed_damage_qualification_consumption_and_shred():
    req = request(6)
    initial = calculate_action(req)
    assert initial.character_states[10000112].c6_remaining == 6
    assert initial.character_reports.get(10000112).activated_durations == {'c2': 15, 'c6': 20}
    req.character_states[10000112] = initial.character_states[10000112]
    req.action = escoffier.cast_c6_followup()
    with pytest.raises(ValueError, match='c6_ready'):
        calculate_action(req)
    for remaining in reversed(range(6)):
        req.character_states[10000112].c6_ready = True
        result = calculate_action(req)
        assert result.damages[0].breakdown.skill_multiplier == 5
        assert result.character_reports.get(10000112).c6_consumed == 1
        assert result.character_states[10000112].c6_remaining == remaining
        assert not result.character_states[10000112].c6_ready
        assert [e.effect_id for e in result.applied_effects] == ['escoffier.inspiration']
        req.character_states[10000112] = result.character_states[10000112]
    req.character_states[10000112].c6_ready = True
    with pytest.raises(ValueError, match='remaining'):
        calculate_action(req)
    req = request(6, escoffier.cast_c6_followup(), hit=False,
                  character_states={10000112: EscoffierState(c6_remaining=1, c6_ready=True)})
    result = calculate_action(req)
    assert not result.damages and not result.applied_effects
    assert result.character_reports.get(10000112).c6_consumed == 1


@pytest.mark.parametrize('cons,context', [
    (1, EscoffierState(c2_stacks=1)), (3, EscoffierState(c4_remaining=1)),
    (5, EscoffierState(c6_remaining=1)),
])
def test_context_requires_matching_constellation(cons, context):
    with pytest.raises(ValueError, match='requires'):
        calculate_action(request(cons, character_states={10000112: context}))


@pytest.mark.parametrize('field,value', [
    ('c2_stacks', 6), ('c2_stacks', -1), ('c2_stacks', True),
    ('c4_remaining', 8), ('c4_remaining', 1.5), ('c4_mode', 'random'),
    ('c6_remaining', 7), ('c6_ready', 1), ('source_id', 10000001),
])
def test_context_validation(field, value):
    with pytest.raises(ValidationError):
        EscoffierState(**{field: value})


def test_context_source_ascension_and_nested_copy_validation():
    with pytest.raises(ValidationError, match='source'):
        ActionRequest(action=Skill(name='hit', multiplier=100, element='ice'),
                      party=[PartyMember(character=load_character('kaeya'))],
                      character_states={10000112: EscoffierState(c2_stacks=1)})
    req = request(4, escoffier.recovery_tick(),
                  character_states={10000112: EscoffierState(c4_mode='triggered', c4_remaining=1)})
    req.party[0].character.ascension = 0
    with pytest.raises(ValueError, match='ascension'):
        calculate_action(req)
    req = request(2)
    invalid = EscoffierState().model_copy(update={'c2_stacks': True})
    with pytest.raises(ValidationError):
        req.character_states[10000112] = invalid
        calculate_action(req)
    req = request(0, escoffier.recovery_tick(),
                  character_states={10000112: EscoffierState(c4_mode='triggered')})
    with pytest.raises(ValueError, match='constellation 4'):
        calculate_action(req)


def test_c2_uses_source_equipment_and_current_weapon_buff():
    req = c2_request()
    caster = req.party[0]
    caster.weapon = load_weapon('symphonistofscents')
    caster.artifacts = artifacts_from_stats(
        main_stats={'sands': 'attack_percent', 'goblet': 'cryo_damage_bonus', 'circlet': 'crit_damage'},
        substats={'flat_attack': 100}, sets={'goldentroupe': 4})
    caster.buffs = [Buff(name='甘美回奏', attack_percent=32)]
    # Evaluate the donor's own normal hit to independently obtain its resolved ATK.
    donor = calculate_damage(SimulationRequest(character=caster.character, skill=escoffier.normal_attack_1(),
        weapon=caster.weapon, artifacts=caster.artifacts, buffs=caster.buffs, off_field=True))
    actual = calculate_action(req).damages[0]
    assert actual.breakdown.additive_base_damage == pytest.approx(donor.breakdown.scaling_stat_value * 2.4)
    # The donor's Cryo goblet and Golden Troupe never become the recipient's damage bonus.
    assert actual.breakdown.damage_bonus_multiplier == 1


def test_constellations_combine_with_weapon_artifacts_and_shred():
    req = request(6, escoffier.cast_burst(), full_party=True)
    req.party[0].weapon = load_weapon('symphonistofscents')
    req.party[0].artifacts = artifacts_from_stats(
        main_stats={'sands': 'attack_percent', 'goblet': 'cryo_damage_bonus', 'circlet': 'crit_damage'},
        substats={}, sets={'goldentroupe': 4})
    initial = calculate_action(req)
    req = apply_effects(req, initial.applied_effects)
    req.active_index = 1
    req.action = escoffier.cast_skill()
    skill = calculate_action(req)
    req.character_states[10000112] = skill.character_states[10000112]
    req.character_states[10000112].c6_ready = True
    req.action = escoffier.cast_c6_followup()
    actual = calculate_action(req).damages[0]
    caster = req.party[0]
    # Unwrapping AppliedEffect must share the trace scope with calculation so
    # the manual path preserves the same origins as calculate_action().
    from gi_simulator.engine.action_log import TraceCollector, trace_scope
    with trace_scope(TraceCollector()):
        expected = calculate_damage(SimulationRequest(character=caster.character, constellation=6,
            skill=escoffier.c6_followup(), weapon=caster.weapon, artifacts=caster.artifacts,
            off_field=True, buffs=[*active_buffs(caster.buffs), *active_buffs(req.enemy_buffs)]))
    assert actual == expected
    assert actual.breakdown.resistance_multiplier > 1
    assert actual.breakdown.damage_bonus_multiplier > 1.7
