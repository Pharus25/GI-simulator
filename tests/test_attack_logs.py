"""Attack views reuse real hit inputs, including timed and ranked reactions."""
import csv
import io
import json
from dataclasses import replace

import pytest

from gi_simulator import (
    ActionCommand, ActionRequest, ActionTiming, AppliedEffect, BattleRequest, BattleResult,
    Buff, BuffOrigin, BuffUsage, DamageResult, Reaction as R, ReactionContext, ReactionModifier,
    Rotation, Skill, SimulationRequest, Swap, Wait, VodyanitsaState,
    calculate_action, calculate_damage, calculate_reaction_damage, simulate_battle, load_character,
)
from gi_simulator.battle.runtime import Battle
from gi_simulator.engine.action_log import TraceCollector, register_buff_source, trace_scope
from gi_simulator.engine.reaction_runtime import build_reaction_request, prepare_reaction_damage
from gi_simulator.extensions.registry import characters
from gi_simulator.models.battle import BattleLog
from enka_helpers import make_character

ESCO, FURI, VODY = 10000112, 10000089, 10000140


def hit(element='cryo', *, units=0, **kwargs):
    return ActionCommand(action=Skill(name='probe', element=element, multiplier=100, **kwargs),
        timing=ActionTiming(duration_frames=0, hit_frames=[0], aura_units=units, icd_frames=0))


def request(steps=None, *, party=None, **kwargs):
    return BattleRequest(party=party or [dict(character='escoffier')],
        rotations=[Rotation(steps=steps or [hit()])], **kwargs)


def attacks(result):
    return [e for e in result.logs if e.kind == 'damage']


def usages(entry):
    return {u['name']: u for u in entry.details['buff_usages']}


def test_normal_usage_filters_fields_and_copies_provider_before_deepcopy():
    character = make_character()
    buff = Buff(name='same', attack_percent=20, healing_bonus=70, elemental_damage_bonus={'cryo': 30, 'pyro': 80})
    second = Buff(name='same', elemental_resistance_shred={'cryo': 15})
    collector = TraceCollector()
    with trace_scope(collector):
        register_buff_source(buff, 'character:first', 'first.rule', owner_id=1)
        register_buff_source(second, 'weapon:second', 'second.rule', owner_id=2)
        result = calculate_damage(SimulationRequest(character=character,
            skill=Skill(name='ice', multiplier=100, element='cryo', damage_type='skill'), buffs=[buff, second,
                Buff(name='wrong type', damage_types=['normal'], attack_percent=100),
                Buff(name='wrong element', elemental_damage_bonus={'pyro': 100})]))
    assert [u.origin.owner_id for u in result.buff_usages] == [1, 2]
    assert result.buff_usages[0].values == {'attack_percent': .2, 'elemental_damage_bonus': .3}
    assert result.buff_usages[1].values == {'elemental_resistance_shred': .15}
    buff.attack_percent = 90
    assert result.buff_usages[0].values['attack_percent'] == .2
    assert result.buff_usages[0].origin.mechanism_id == 'first.rule'


def test_additive_and_amplifying_use_only_applicable_reaction_modifiers():
    buffs = [Buff(name='legacy amp', reaction_bonus=20), Buff(name='scoped additive', reaction_modifiers=[
        ReactionModifier(reactions={R.AGGRAVATE}, damage_bonus=30),
        ReactionModifier(reactions={R.MELT}, damage_bonus=90)])]
    result = calculate_damage(SimulationRequest(character=make_character(),
        skill=Skill(name='aggravate', element='electro', multiplier=100), reaction=R.AGGRAVATE, buffs=buffs))
    assert [u.name for u in result.buff_usages] == ['scoped additive']
    assert result.buff_usages[0].values == {'reaction.damage_bonus': .3}
    assert result.breakdown.additive_reaction_damage > 0


def test_same_frame_post_hit_buff_applies_only_to_next_hit(monkeypatch):
    registration = characters()['escoffier']
    original = registration.hooks()
    def after_hit(world, resolution, context, effects, events):
        effects.applied_effects.append(AppliedEffect(source_id=ESCO, effect_id='late', target='member',
            target_index=0, buff=Buff(name='late attack', attack_percent=50)))
    hooks = replace(original, after_hit=after_hit)
    monkeypatch.setitem(characters(), 'escoffier', replace(registration, hooks_loader=lambda: hooks))
    result = simulate_battle(request([ActionCommand(action='normal_attack_3',
        timing=ActionTiming(duration_frames=0, hit_frames=[0, 0], aura_units=0))], log_mode='attacks'))
    assert result.completed, result.error
    first, second = result.logs
    assert first.frame == second.frame == 0
    assert 'late attack' not in usages(first)
    assert usages(second)['late attack']['values'] == {'attack_percent': .5}
    assert first.details['hit'] == 0 and second.details['hit'] == 1


def test_effect_expiry_and_exclusive_selection_are_reflected_in_hit():
    origin = BuffOrigin(source='character:escoffier', owner_id=ESCO)
    effects = [AppliedEffect(source_id=ESCO, effect_id=name, target='member', target_index=0,
        duration=.5, exclusive_group='attack test', strength=strength, origin=origin,
        buff=Buff(name=name, attack_percent=strength)) for name, strength in [('weak', 10), ('strong', 40)]]
    result = simulate_battle(request([hit(), Wait(frames=30), hit()],
        party=[dict(character='escoffier', buffs=effects)], log_mode='attacks'))
    first, second = result.logs
    assert set(usages(first)) == {'strong'}
    assert second.details['buff_usages'] == []


@pytest.mark.parametrize('reaction,element', [(R.BLOOM, 'dendro'), (R.LUNAR_CHARGED, 'electro')])
def test_reaction_formula_filters_unused_stats_and_fixed_crit_overrides(reaction, element):
    buffs = [Buff(name='ordinary', attack_percent=40, damage_bonus=50, defense_shred=30),
        Buff(name='mastery', elemental_mastery=200), Buff(name='panel crit', crit_rate=30, crit_damage=100),
        Buff(name='resist', elemental_resistance_shred={element: 20}),
        Buff(name='fixed low', reaction_modifiers=[ReactionModifier(fixed_crit_rate=20, fixed_crit_damage=40)]),
        Buff(name='fixed high', reaction_modifiers=[ReactionModifier(fixed_crit_rate=10, fixed_crit_damage=100)]),
        Buff(name='wrong reaction', reaction_modifiers=[ReactionModifier(reactions={R.STELLAR_SWIRL}, damage_bonus=80)])]
    world = ActionRequest(party=[dict(character=load_character('escoffier'), buffs=buffs)], action=hit().action)
    damage = calculate_reaction_damage(build_reaction_request(world, reaction, element, {ESCO}))
    selected = {u.name: u.values for u in damage.contributions[0].buff_usages}
    assert set(selected) == {'mastery', 'resist', 'fixed low', 'fixed high'}
    assert selected['fixed low'] == {'reaction.fixed_crit_rate': .2}
    assert selected['fixed high'] == {'reaction.fixed_crit_rate': .1, 'reaction.fixed_crit_damage': 1}
    assert damage.effective_crit_rate == pytest.approx(.3)


def test_noncritical_transformative_does_not_claim_ordinary_crit_or_damage_bonus():
    world = ActionRequest(party=[dict(character=load_character('escoffier'), buffs=[
        Buff(name='ignored', damage_bonus=50, crit_rate=40, crit_damage=100),
        Buff(name='EM', elemental_mastery=120)])], action=hit().action)
    result = calculate_reaction_damage(build_reaction_request(world, R.BURNING, 'pyro', {ESCO}))
    assert [u.name for u in result.contributions[0].buff_usages] == ['EM']


def test_direct_mastery_scaling_and_scoped_modifiers_show_in_atomic_log():
    result = calculate_action(ActionRequest(party=[dict(character=load_character('escoffier'), buffs=[
        Buff(name='EM input', elemental_mastery=300),
        Buff(name='lunar input', reaction_modifiers=[ReactionModifier(reactions={R.LUNAR_BLOOM}, damage_bonus=25)]),
        Buff(name='ignored ATK', attack_percent=100)])], action=Skill(name='dew', element='dendro',
            multiplier=300, scaling_stat='elemental_mastery', reaction_damage=R.LUNAR_BLOOM)))
    assert 'EM input' in result.buff_log[0] and 'lunar input' in result.buff_log[0]
    assert 'ignored ATK' not in result.buff_log[0]
    assert '+25%' in result.buff_log[0]


@pytest.mark.parametrize('reaction,pair,wait', [(R.ELECTRO_CHARGED, ('hydro', 'electro'), 60),
                                             (R.BURNING, ('dendro', 'pyro'), 30)])
def test_snapshot_offense_and_live_resistance_are_both_reported(reaction, pair, wait):
    b = Battle(request([hit(pair[0], units=4), hit(pair[1], units=4)],
        party=[dict(character='escoffier', buffs=[Buff(name='old EM', elemental_mastery=100)])], log_mode='attacks'))
    out = b.run()
    if reaction == R.BURNING:
        # The first burning tick applies Pyro and refreshes its offensive snapshot.
        b.advance(15)
    b.world.party[0].buffs[:] = [Buff(name='new EM', elemental_mastery=800)]
    b.apply_effect(AppliedEffect(source_id=ESCO, effect_id='late resist', target='enemy',
        buff=Buff(name='live resist', resistance_shred=20)))
    b.advance(wait)
    tick = [e for e in out.logs if e.details.get('reaction') == reaction.value][-1]
    used = usages(tick)
    assert set(used) == {'old EM', 'live resist'}
    assert used['old EM']['timing'] == 'snapshot'
    assert used['live resist']['timing'] == 'dynamic'


def test_dynamic_lunar_uses_new_stats_and_keeps_contributor_sources():
    b = Battle(request([hit('hydro', units=4), Swap(actor='furina', frames=0), hit('electro', units=4)],
        party=[dict(character='escoffier', buffs=[Buff(name='first EM', elemental_mastery=100)]),
               dict(character='furina', buffs=[Buff(name='second EM', elemental_mastery=200)])],
        reaction_context=ReactionContext(enabled_variants={R.LUNAR_CHARGED}), log_mode='attacks'))
    out = b.run()
    b.advance(10)
    b.world.party[0].buffs[:] = [Buff(name='new EM', elemental_mastery=300)]
    b.advance(130)
    ticks = [e for e in out.logs if e.details.get('reaction') == R.LUNAR_CHARGED.value]
    assert set(usages(ticks[0])) == {'first EM', 'second EM'}
    assert set(usages(ticks[1])) == {'new EM', 'second EM'}
    assert usages(ticks[1])['new EM']['recipient_id'] == ESCO
    assert usages(ticks[1])['second EM']['recipient_id'] == FURI
    text = out.format_attacks()
    assert text.count('贡献者') == 4
    assert text.count(' · 伤害 ') == len(out.logs)
    assert out.total_damage == pytest.approx(sum(e.details['amount'] for e in out.logs))


def test_vodyanitsa_hook_origin_and_rendering_never_consume_again():
    b = Battle(request([hit('cryo', units=1), Swap(actor='furina', frames=0), hit('anemo', units=1)],
        party=[dict(character='escoffier'), dict(character='furina'), dict(character='vodyanitsa',
            constellation=6, buffs=[Buff(name='HP', flat_hp=50000)])],
        character_states={VODY: VodyanitsaState(song_active=True, lead_remaining=2, chorus_remaining=2)},
        reaction_context=ReactionContext(enabled_variants={R.STELLAR_SWIRL}), log_mode='attacks'))
    out = b.run()
    before = b.world.character_states[VODY].model_copy(deep=True)
    stellar = out.logs[-1]
    modifiers = [u for u in stellar.details['buff_usages'] if u['origin']['owner_id'] == VODY
                 and 'reaction.additive_base_damage' in u['values']]
    assert len(modifiers) == 2
    assert all(u['origin']['source'] == 'character:vodyanitsa' for u in modifiers)
    assert all('reaction.additive_base_damage' in u['values'] for u in modifiers)
    assert '遥久之歌' in out.format_attacks()
    assert out.format_attacks() == out.format_attacks()
    assert b.world.character_states[VODY] == before
    assert before.lead_remaining == 1 and before.chorus_remaining == 1


def test_log_modes_preserve_damage_states_and_exact_attack_sequence():
    from examples.reactions import requests
    for _, req in requests():
        results = {}
        for mode in ('full', 'attacks', 'none'):
            req.log_mode = mode
            req.detailed_log = False  # explicit mode wins
            result = simulate_battle(req)
            assert result.completed, result.error
            results[mode] = result
        full, compact, quiet = (results[mode] for mode in ('full', 'attacks', 'none'))
        assert full.total_damage == compact.total_damage == quiet.total_damage
        assert full.final_state == compact.final_state == quiet.final_state
        assert full.damage_by_character == compact.damage_by_character == quiet.damage_by_character
        assert full.reaction_outputs == compact.reaction_outputs == quiet.reaction_outputs
        assert attacks(full) == compact.logs
        assert full.format_attacks() == compact.format_attacks()
        assert quiet.logs == [] and quiet.format_attacks() == ''


@pytest.mark.parametrize('detailed,mode,expected', [(False, None, False), (True, None, True),
    (False, 'attacks', True), (True, 'none', False)])
def test_legacy_switch_and_explicit_mode_precedence(detailed, mode, expected):
    out = simulate_battle(request(log_mode=mode, detailed_log=detailed))
    assert bool(out.logs) == expected


def test_zero_damage_kept_misses_and_non_damage_events_hidden():
    zero = hit()
    zero.action.multiplier = 0
    missed = hit()
    missed.hit = False
    out = simulate_battle(request([zero, missed, Wait(frames=10)], log_mode='attacks'))
    assert out.completed and len(out.logs) == 1
    assert out.logs[0].details['amount'] == 0
    assert out.logs[0].details['buff_usages'] == []
    assert '本击 Buff：无' in out.format_attacks()


def test_result_roundtrip_csv_and_legacy_missing_provenance():
    out = simulate_battle(request(log_mode='attacks', party=[dict(character='escoffier',
        buffs=[Buff(name='crit', crit_rate=20)])]))
    restored = BattleResult.model_validate_json(out.model_dump_json())
    assert restored.model_dump() == out.model_dump()
    assert restored.format_attacks() == out.format_attacks()
    rows = list(csv.DictReader(io.StringIO(out.to_csv())))
    assert [json.loads(row['details']) for row in rows] == [e.details for e in out.logs]
    old = BattleResult(logs=[BattleLog(frame=0, sequence=1, kind='damage', actor=ESCO,
        details={'skill': 'old hit', 'amount': 123})])
    assert 'Buff 明细未记录' in old.format_attacks()
    current = calculate_damage(SimulationRequest(character=make_character(), skill=hit().action))
    legacy = current.model_dump()
    legacy.pop('buff_usages')
    assert DamageResult.model_validate(legacy).buff_usages is None


def test_usage_metadata_does_not_change_damage_formula():
    world = ActionRequest(party=[dict(character=load_character('escoffier'))], action=hit().action)
    raw = build_reaction_request(world, R.LUNAR_CHARGED, 'electro', {ESCO})
    first = calculate_reaction_damage(raw)
    raw.contributors[0].buff_usages = [BuffUsage(name='metadata only', recipient_id=ESCO,
                                              values={'elemental_mastery': 100000})]
    second = calculate_reaction_damage(raw)
    assert first.expected == second.expected
    assert first.non_critical == second.non_critical


def test_equipment_reaction_hook_labels_its_modifier_without_mutating_provider(monkeypatch):
    from gi_simulator import load_weapon
    from gi_simulator.equipment.types import EquipmentEffect
    from gi_simulator.extensions.registry import EQUIPMENT, equipment_registration
    skirk = 10000114
    modifier = ReactionModifier(damage_bonus=25)
    class Effect(EquipmentEffect):
        def prepare_reaction_damage(self, context, world, damage):
            return {skirk: [modifier]}
    registration = equipment_registration('weapon:azurelight')
    monkeypatch.setitem(EQUIPMENT, 'weapon:azurelight', replace(registration, effect_loader=Effect))
    world = ActionRequest(party=[dict(character=load_character('skirk'), weapon=load_weapon('azurelight'))], action=hit().action)
    damage = build_reaction_request(world, R.LUNAR_CHARGED, 'electro', {skirk})
    result = prepare_reaction_damage(world, damage).result
    usage = next(u for u in result.contributions[0].buff_usages if 'reaction.damage_bonus' in u.values)
    assert usage.origin.source == 'weapon:azurelight' and usage.origin.owner_id == skirk
    assert modifier.origin is None and modifier.name == ''


def test_skirk_scalar_modifiers_keep_character_sources():
    from gi_simulator import SkirkState
    from gi_simulator.skills.skirk import actions as skirk
    skirk_id = 10000114
    out = calculate_action(ActionRequest(party=[dict(character=load_character('skirk')),
        dict(character=load_character('escoffier'))], action=skirk.cast_burst_ruin(),
        character_states={skirk_id: SkirkState(subtlety=60, crossing_sources=[ESCO])}))
    for damage in out.damages:
        usages = [u for u in damage.buff_usages if u.category == 'modifier']
        assert {k for u in usages for k in u.values} == {'talent_multiplier', 'resource_multiplier'}
        assert all(u.origin.owner_id == skirk_id for u in usages)
    assert '死河渡断' in out.buff_log[0] and '蛇之狡谋' in out.buff_log[0]


def test_artifact_panel_is_not_listed_as_a_passive_buff():
    from gi_simulator import artifacts_from_stats
    character = load_character('escoffier')
    artifacts = artifacts_from_stats(main_stats={'sands': 'attack_percent', 'goblet': 'cryo_damage_bonus',
                                                 'circlet': 'crit_damage'}, substats={})
    result = calculate_damage(SimulationRequest(character=character, skill=hit().action, artifacts=artifacts))
    assert result.buff_usages == []
    baseline = calculate_damage(SimulationRequest(character=character, skill=hit().action))
    assert result.expected > baseline.expected


def test_multiple_additive_providers_are_all_kept_on_one_hit():
    from gi_simulator import SkirkState, EscoffierState
    from gi_simulator.skills.skirk import actions as skirk
    skirk_id = 10000114
    result = calculate_action(ActionRequest(action=skirk.cast_flash_normal_attack_1(), party=[
        dict(character=load_character('skirk')), dict(character=load_character('escoffier'), constellation=2),
        dict(character=load_character('vodyanitsa'), buffs=[Buff(name='HP', flat_hp=50000)])],
        character_states={skirk_id: SkirkState(stance='flash', subtlety=45),
            ESCO: EscoffierState(c2_stacks=2), VODY: VodyanitsaState(song_active=True, lead_remaining=2)}))
    damage = result.damages[0]
    additive = [u for u in damage.buff_usages if 'additive_base_damage' in u.values]
    assert {u.origin.owner_id for u in additive} == {ESCO, VODY}
    assert sum(u.values['additive_base_damage'] for u in additive) == damage.breakdown.additive_base_damage
    assert result.character_states[ESCO].c2_stacks == 1
    assert result.character_states[VODY].lead_remaining == 1


def test_furina_hit_modifiers_keep_real_source_in_battle():
    result = simulate_battle(request([ActionCommand(action='skill'), ActionCommand(action='normal_attack_1'), Wait(frames=150)],
        party=[dict(character='furina', constellation=6)], log_mode='attacks'))
    assert result.completed, result.error
    modifiers = [u for e in result.logs for u in e.details['buff_usages'] if u['category'] == 'modifier']
    assert {key for u in modifiers for key in u['values']} == {'talent_multiplier', 'additive_base_damage'}
    assert all(u['origin']['owner_id'] == FURI for u in modifiers)
