"""Single-target reaction chains, lifecycles and existing role integration."""
from copy import deepcopy
from dataclasses import replace

import pytest
from gi_simulator import (
    ActionCommand, ActionRequest, ActionTiming, AttachmentConfig, BattleRequest, Buff, Element, Reaction as R,
    ReactionContext, ReactionModifier, Rotation, ScheduledEvent, Skill, Swap, Wait, PickUpCrystallize,
    ReactionEvent, StellarDamageEvent, VodyanitsaState, simulate_battle, calculate_action, load_character,
)
from gi_simulator.battle.runtime import Battle
from gi_simulator.battle.gauges import Aura
from gi_simulator.extensions.registry import characters
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.engine.reaction_runtime import build_reaction_request, prepare_reaction_damage

ESCO, FURI, VODY, SKIRK = 10000112, 10000089, 10000140, 10000114


def hit(element, *, units=1, name=None, timing=None, **skill):
    return ActionCommand(action=Skill(name=name or element, element=element, multiplier=0, **skill),
        timing=ActionTiming(**{'duration_frames': 0, 'hit_frames': [0], 'aura_units': units,
                              'icd_frames': 0, **(timing or {})}))


def battle(steps, *, variants=(), party=None, **kwargs):
    return Battle(BattleRequest(party=party or [dict(character='escoffier')],
        reaction_context=ReactionContext(enabled_variants=set(variants)),
        rotations=[Rotation(steps=steps or [Wait(frames=0)])], **kwargs))


def run(steps, **kwargs):
    b = battle(steps, **kwargs)
    result = b.run()
    assert result.completed, result.error
    return b, result


def reactions(result):
    return [e.details['reaction'] for e in result.logs if e.kind == 'reaction']


def reaction_damage(result, kind=None):
    return [e for e in result.logs if e.kind == 'damage' and 'reaction_damage' in e.details
            and (kind is None or e.details['reaction'] == kind)]


def test_standard_icd_counter_does_not_reset_time_anchor():
    steps = []
    for frame in (0, 30, 60, 90, 150):
        command = hit('pyro', timing={'icd_frames': 150})
        command.start_frame = frame
        steps.append(command)
    b, out = run(steps)
    assert [e.frame for e in out.logs if e.kind == 'aura'] == [0, 90, 150]
    assert b.elements.icd[ESCO, 'pyro'] == (150, 1)


def test_custom_finite_icd_sequence_and_reset():
    steps = []
    for frame in (0, 1, 2, 3, 150):
        command = hit('electro', timing={'icd_frames': 150, 'icd_sequence': [.5, 0, 1.5]})
        command.start_frame = frame
        steps.append(command)
    _, out = run(steps)
    assert [(e.frame, e.details['aura_units']) for e in out.logs if e.kind == 'aura'] == [(0, .5), (2, 1.5), (150, .5)]


def test_standard_sequence_ends_after_24_hits_until_time_reset():
    _, out = run([hit('pyro', timing={'icd_frames': 150}) for _ in range(30)])
    assert len([e for e in out.logs if e.kind == 'aura']) == 8


@pytest.mark.parametrize('first,second,expected', [
    ('pyro', 'electro', ['overloaded']), ('cryo', 'electro', ['superconduct']),
    ('hydro', 'electro', ['electro_charged']), ('pyro', 'dendro', ['burning']),
    ('hydro', 'dendro', ['bloom']), ('dendro', 'electro', ['quicken']),
    ('cryo', 'anemo', ['swirl']), ('hydro', 'geo', ['crystallize']),
])
def test_ordinary_reaction_pair(first, second, expected):
    _, out = run([hit(first), hit(second)])
    assert reactions(out) == expected


@pytest.mark.parametrize('order', [('cryo', 'dendro'), ('dendro', 'cryo')])
def test_freeze_bloom_priority_independent_of_insertion_order(order):
    a = Aura()
    for e in order:
        a.resolve(e, 1, owner=ESCO)
    results = a.resolve('hydro', 1, owner=FURI)
    assert [e.reaction for e in results] == [R.FREEZE, R.BLOOM]
    assert a.amount('dendro') == pytest.approx(.7)
    assert a.frozen == 1.6


def test_overvape_and_ec_quicken_two_core_chain():
    a = Aura()
    a.resolve('hydro', 1, owner=FURI)
    a.resolve('electro', 1, owner=ESCO)
    reverse = deepcopy(a)
    reverse.values = dict(reversed(list(reverse.values.items())))
    for gauge in (a, reverse):
        results = gauge.resolve('pyro', 1, owner=ESCO)
        assert [e.reaction for e in results] == [R.OVERLOADED, R.VAPORIZE]
        assert gauge.amount('hydro') == pytest.approx(.7)
    _, out = run([hit('hydro', units=4), hit('electro'), hit('dendro'), Wait(frames=30)])  # 核心 30 帧后生成
    assert reactions(out) == ['electro_charged', 'quicken', 'bloom', 'bloom']
    assert len(out.final_state['reactions']['cores']) == 2


def test_quicken_dendro_share_one_bloom_and_fuel_is_consumed():
    a = Aura()
    a.resolve('dendro', 1)
    a.resolve('electro', 1)
    a.resolve('dendro', 1)
    result = a.resolve('hydro', 1)
    assert [r.reaction for r in result] == [R.BLOOM]
    assert a.amount('dendro') == pytest.approx(.3)
    assert a.amount('quicken') == pytest.approx(.3)
    assert a.resolve('pyro', 1)[0].reaction == R.BURNING


def test_freeze_stellar_swirl_contributors_exclude_hydro_only_actor():
    a = Aura()
    a.resolve('cryo', 1, owner=ESCO)
    a.resolve('hydro', 1, owner=FURI)
    result = a.resolve('anemo', 1, owner=VODY, enabled={R.STELLAR_SWIRL})
    assert result[-1].contributors == {ESCO, VODY}
    assert FURI not in result[-1].contributors


def test_contributors_leave_when_their_own_gauge_expires():
    a = Aura()
    a.resolve('hydro', 1, owner=FURI)
    a.advance(300)
    a.resolve('hydro', 1, owner=ESCO)
    a.advance(571)
    assert a.sources('hydro') == {ESCO}
    assert a.amount('hydro') > 0


def test_weak_quicken_refresh_preserves_existing_contributor_gauge():
    a = Aura()
    a.resolve('electro', 4, owner=FURI)
    a.resolve('dendro', 4, owner=ESCO)
    a.resolve('electro', .1, owner=FURI)
    a.resolve('dendro', .1, owner=VODY)
    a.consume('quicken', .1)
    assert a.sources('quicken') == {FURI, ESCO}
    assert a.source_units['quicken'][FURI] == pytest.approx(3.1)


def test_shatter_independent_of_elemental_icd_and_no_fake_notifications():
    steps = [hit('geo', timing={'icd_frames': 150}), hit('hydro'), hit('cryo'),
             hit('geo', timing={'icd_frames': 150})]
    _, out = run(steps)
    assert reactions(out) == ['freeze', 'shatter']
    assert len(reaction_damage(out, 'shatter')) == 1


def test_crystallize_global_gate_also_prevents_gauge_consumption():
    b, out = run([hit('hydro', units=4), hit('geo'), hit('geo'), Wait(frames=23)])
    assert reactions(out) == ['crystallize']
    assert b.elements.gauge.amount('hydro') == pytest.approx(2.7 - 23 * 3.2 / 1020)
    shard = next(x for x in out.reaction_outputs if x['kind'] == 'crystallize_shard')
    assert shard['frame'] == 23 and shard['shield'] == 1851.0603
    assert (shard['pickup_frame'], shard['expires']) == (54, 923)
    assert len(b.elements.effects.shards) == 1


def _shields(result):
    return [e.details['event'] for e in result.logs if e.kind == 'reaction_event' and e.details['event']['kind'] == 'shield']


def test_crystallize_shard_pickup_waits_until_31_frames_after_spawn():
    steps = [hit('hydro', units=4), hit('geo'), Wait(frames=53), PickUpCrystallize(),
             Wait(frames=1), PickUpCrystallize(element='pyro'), PickUpCrystallize(element='hydro'), PickUpCrystallize()]
    b, out = run(steps)
    picks = [x for x in out.reaction_outputs if x['kind'] == 'crystallize_pickup']
    assert [x['frame'] for x in picks] == [54]
    assert picks[0]['target_id'] == ESCO and picks[0]['element'] == 'hydro'
    (shield,) = _shields(out)
    assert shield['shield_type'] == 'crystallize' and shield['element'] == 'hydro'
    assert shield['source_id'] == ESCO and shield['duration'] == pytest.approx(906 / 60)
    assert b.world.shielded and not b.elements.effects.shards
    b.advance(54 + 906)
    assert not b.world.shielded


def test_crystallize_shards_limit_three_and_expire_after_15_seconds():
    steps = []
    for _ in range(4):
        steps += [hit('pyro'), hit('geo'), Wait(frames=60)]
    b, out = run(steps)
    assert sorted(b.elements.effects.shards) == [2, 3, 4]
    b.advance(23 + 60 + 900)
    assert sorted(b.elements.effects.shards) == [3, 4]


def test_auto_crystallize_pickup_at_earliest_frame():
    _, out = run([hit('cryo'), hit('geo'), Wait(frames=60)], auto_crystallize_pickup=True)
    picks = [x for x in out.reaction_outputs if x['kind'] == 'crystallize_pickup']
    assert [(x['frame'], x['element']) for x in picks] == [(54, 'cryo')]


def test_superconduct_physical_shred_expires_independently():
    b, out = run([hit('electro'), hit('cryo')])
    assert b.world.enemy_buffs[-1].buff.elemental_resistance_shred[Element.NONE] == .4
    b.advance(720)
    assert not b.world.enemy_buffs


def test_ec_snapshot_owner_refresh_and_stale_tick_cancellation():
    steps = [hit('hydro', units=4), hit('electro', units=4), Wait(frames=30),
             Swap(actor='furina', frames=0), hit('hydro', units=4), Wait(frames=50),
             hit('pyro', units=10), Wait(frames=200)]
    b, out = run(steps, party=[dict(character='escoffier'), dict(character='furina')])
    ticks = reaction_damage(out, 'electro_charged')
    assert [(x.frame, x.actor) for x in ticks] == [(10, ESCO), (70, FURI)]
    assert b.elements.effects.ec is None


def test_ec_first_tick_delay_cadence_and_delayed_wane():
    # gcsim TryAddEC：新感电的首跳在触发后 10 帧，之后每 60 帧；进行中刷新不额外跳伤；
    # 每跳造成伤害 6 帧后水雷各消耗 0.4U。
    b, out = run([hit('hydro', units=2), hit('electro', units=2)])
    b.advance(9)
    assert not reaction_damage(out, 'electro_charged')
    b.advance(15)
    assert [x.frame for x in reaction_damage(out, 'electro_charged')] == [10]
    hydro = b.elements.gauge.amount('hydro')
    b.advance(16)
    assert hydro - b.elements.gauge.amount('hydro') == pytest.approx(.4, abs=.01)
    _, out = run([hit('hydro', units=2), hit('electro', units=2), Wait(frames=30), hit('electro'), Wait(frames=110)])
    assert [x.frame for x in reaction_damage(out, 'electro_charged')] == [10, 70, 130]


def test_ec_restarting_inside_damage_gate_terminates_and_preserves_aura():
    steps = [hit('hydro'), hit('electro'), hit('pyro', units=4), hit('hydro'), hit('electro'), Wait(frames=120)]
    _, out = run(steps)
    assert len(reaction_damage(out, 'electro_charged')) <= 3


def test_pyro_on_ongoing_burning_keeps_fuel_and_dendro_overwrites_it():
    """gcsim TryBurning：燃烧进行中火元素不改燃料；草元素以 0.8 倍附着量覆盖燃料（可以变少）。"""
    a = Aura()
    a.resolve('pyro', 1)
    a.resolve('dendro', 2)
    assert a.burning_fuel == pytest.approx(1.6)
    a.resolve('dendro', 1)
    assert a.burning_fuel == pytest.approx(.8)
    a.advance(60)
    fuel = a.burning_fuel
    assert a.amount('dendro') > fuel
    a.resolve('pyro', 1)
    assert a.burning_fuel == pytest.approx(fuel)


def test_burning_ticks_refresh_owner_and_stop_with_fuel():
    b, out = run([hit('dendro'), hit('pyro'), Wait(frames=30), Swap(actor='furina', frames=0),
                  hit('dendro'), Wait(frames=200)],
                 party=[dict(character='escoffier'), dict(character='furina')])
    ticks = reaction_damage(out, 'burning')
    assert [e.frame for e in ticks[:2]] == [15, 30]
    assert ticks[-1].actor == FURI
    assert not b.elements.gauge.burning
    assert not b.elements.gauge.amount('dendro')
    assert any(x['kind'] == 'self_damage' for x in out.reaction_outputs)


def test_burning_restarted_after_fuel_runs_out_restarts_tick_schedule():
    # 0.56U 燃料第 84 帧烧完；第 85 帧的草元素重新触发燃烧，跳伤从新起点每 15 帧（gcsim burningTickSrc），不沿用旧节奏。
    again = hit('dendro')
    again.start_frame = 85
    _, out = run([hit('pyro', units=4), hit('dendro', units=0.7), again, Wait(frames=60)])
    assert [e.frame for e in reaction_damage(out, 'burning')] == [15, 30, 45, 60, 75, 100, 115, 130, 145]


@pytest.mark.parametrize('trigger,reaction', [('electro', 'hyperbloom'), ('pyro', 'burgeon')])
def test_core_transformation_removes_old_expiry_and_limits_damage(trigger, reaction):
    steps = [hit('dendro', units=4), *[hit('hydro') for _ in range(5)], Wait(frames=30), hit(trigger),
             Wait(frames=400)]
    b, out = run(steps)
    assert len(reaction_damage(out, reaction)) == 2
    assert not reaction_damage(out, 'bloom')
    assert not b.elements.effects.cores
    assert not any(len(k) == 3 for k in b.elements.icd)


def test_core_capacity_overflow_natural_expiry_and_current_stats():
    steps = [hit('dendro', units=8), *[hit('hydro') for _ in range(6)], Wait(frames=360)]
    _, out = run(steps)
    assert len([e for e in out.logs if e.kind == 'reaction_construct' and e.details['operation'] == 'overflow']) == 1
    ticks = reaction_damage(out, 'bloom')
    # 第六个核心在第 30 帧生成时挤掉最早的一个（1 帧后爆炸）；其余生成后 300 帧消失、再 1 帧爆炸，每 30 帧至多两次。
    assert [e.frame for e in ticks] == [31, 331, 331]
    assert not out.final_state['reactions']['cores']


def test_new_core_has_independent_icd_when_enemy_is_blocked():
    steps = [hit('electro', timing={'icd_frames': 150}), hit('dendro'), hit('hydro'), Wait(frames=30),
             hit('electro', timing={'icd_frames': 150}), Wait(frames=60)]
    _, out = run(steps)
    assert reactions(out) == ['quicken', 'bloom', 'hyperbloom']
    assert [e.frame for e in reaction_damage(out, 'hyperbloom')] == [30 + 60]  # 超绽放伤害在命中后 60 帧


@pytest.mark.parametrize('variant,pair,base', [
    (R.LUNAR_CHARGED, ('hydro', 'electro'), 'electro_charged'),
    (R.LUNAR_BLOOM, ('dendro', 'hydro'), 'bloom'),
    (R.LUNAR_CRYSTALLIZE, ('hydro', 'geo'), 'crystallize'),
    (R.STELLAR_CONDUCT, ('electro', 'cryo'), 'superconduct'),
    (R.STELLAR_SWIRL, ('cryo', 'anemo'), 'swirl'),
])
def test_variants_replace_without_double_base_reaction(variant, pair, base):
    _, out = run([hit(pair[0]), hit(pair[1])], variants={variant})
    assert reactions(out) == [variant.value]
    assert base not in reactions(out)
    if variant in (R.LUNAR_BLOOM, R.STELLAR_CONDUCT):
        assert not reaction_damage(out)


def test_variant_replacement_scope_is_only_hydro_crystallize_and_cryo_swirl():
    _, out = run([hit('pyro'), hit('anemo'), hit('geo')], variants={R.LUNAR_CRYSTALLIZE, R.STELLAR_SWIRL})
    assert reactions(out) == ['swirl', 'crystallize']


def test_lunar_cloud_dynamic_contributors_and_lifetime():
    b, out = run([hit('hydro', units=4), Swap(actor='furina', frames=0), hit('electro', units=4), Wait(frames=340)],
        party=[dict(character='escoffier'), dict(character='furina')], variants={R.LUNAR_CHARGED})
    ticks = reaction_damage(out, 'lunar_charged')
    assert [e.frame for e in ticks] == [9, 135, 261]
    assert all(set(e.details['attribution']) == {str(ESCO), str(FURI)} for e in ticks)
    assert b.elements.effects.cloud is None
    assert out.total_damage == pytest.approx(sum(out.damage_by_character.values()))


def test_lunar_bloom_dew_queue_consumption_and_cap():
    steps = [hit('dendro', units=8), hit('hydro'), Wait(frames=120), hit('hydro'), Wait(frames=180)]
    b, out = run(steps, variants={R.LUNAR_BLOOM})
    dew = [o for o in out.reaction_outputs if o['kind'] == 'verdant_dew']
    assert [o['frame'] for o in dew] == [150, 300]
    b.elements.effects.consume_resource(1)
    assert b.elements.effects.context.verdant_dew == 1
    with pytest.raises(ValueError):
        b.elements.effects.consume_resource(2)
    for _ in range(5):
        b.elements.effects.generate_dew(ESCO)
    b.advance(750)
    assert b.elements.effects.context.verdant_dew == 3


def test_lunar_crystallize_harmony_uses_actual_contributors_only():
    b, out = run([hit('hydro', units=4), Swap(actor='furina', frames=0), hit('geo'), hit('geo'), hit('geo'), Wait(frames=600)],
        party=[dict(character='escoffier'), dict(character='furina'), dict(character='vodyanitsa')],
        variants={R.LUNAR_CRYSTALLIZE})
    assert reactions(out) == ['lunar_crystallize'] * 3
    ticks = reaction_damage(out, 'lunar_crystallize')
    assert [e.frame for e in ticks] == [23, 35, 47]
    assert all(set(e.details['attribution']) == {str(ESCO), str(FURI)} for e in ticks)
    assert b.elements.effects.moondrift is None


def test_stellar_field_counts_effective_applications_and_updates_every_four_seconds():
    # 同角色计数冷却 6 帧且到期当帧仍有效（gcsim）：间隔 6 帧的冰附着不计数，间隔 7 帧的雷附着计数。
    steps = [hit('electro'), hit('cryo'), Wait(frames=6), hit('cryo', name='count'),
             hit('cryo', name='count'), Wait(frames=6), hit('cryo'), Wait(frames=1), hit('cryo', units=0),
             hit('electro'), Wait(frames=227)]
    b, out = run(steps, variants={R.STELLAR_CONDUCT})
    assert b.elements.effects.field['stacks'] == 2
    assert b.elements.effects.field['recorded'] == 0
    assert b.elements.effects.direct_coefficient(R.STELLAR_CONDUCT) == pytest.approx(1.5)
    assert not reaction_damage(out)
    buffs = resolve_member_snapshot(b.world, 0).totals['elemental_damage_bonus']
    assert buffs[Element.CRYO] == pytest.approx(.3)


def test_stellar_vortex_growth_detonation_secondary_application_and_no_stale_damage():
    steps = []
    for _ in range(6):
        steps += [hit('cryo'), hit('anemo')]
    steps += [Wait(frames=200)]
    b, out = run(steps, variants={R.STELLAR_SWIRL})
    ticks = reaction_damage(out, 'stellar_swirl')
    assert len(ticks) == 7
    assert ticks[-1].frame == 0
    assert ticks[-1].details['reaction_multiplier'] == 3
    assert b.elements.effects.vortex is None
    assert any(e.kind == 'aura' and e.details.get('secondary') for e in out.logs)


def test_stellar_explosion_can_melt_through_shared_resolver():
    _, out = run([hit('cryo'), hit('anemo', units=2), hit('pyro'), Wait(frames=181)], variants={R.STELLAR_SWIRL})
    assert reactions(out) == ['stellar_swirl', 'melt']
    explosion = reaction_damage(out)[-1]
    assert explosion.details['reaction_damage']['contributions'][0]['non_critical'] > 2 * 1446.8535


def test_radiance_priority_and_expiry():
    b, _ = run([], variants={R.STELLAR_CONDUCT, R.STELLAR_SWIRL})
    f = b.elements.effects
    f.enter_radiance(R.STELLAR_SWIRL, 480)
    f.enter_radiance(R.STELLAR_CONDUCT, 240)
    f.enter_radiance(R.STELLAR_SWIRL, 480)
    assert f.radiance[ESCO]['reaction'] == R.STELLAR_CONDUCT
    # 装备等无战斗上下文的规则读取 request.radiance，与反应系统同步。
    assert b.world.radiance[ESCO] == R.STELLAR_CONDUCT
    b.advance(240)
    assert not f.radiance and not b.world.radiance


def test_explicit_direct_damage_consumes_dew_and_requires_capability():
    direct = hit('dendro', units=0, reaction_damage=R.LUNAR_BLOOM, verdant_dew_cost=1)
    direct.action.multiplier = 1
    request = BattleRequest(party=[dict(character='escoffier')], rotations=[Rotation(steps=[direct])],
        reaction_context=ReactionContext(enabled_variants={R.LUNAR_BLOOM}, verdant_dew=1))
    result = simulate_battle(request)
    assert result.completed, result.error
    assert len(reaction_damage(result)) == 1
    assert result.final_state['reactions']['context']['verdant_dew'] == 0
    assert not reactions(result)
    request.reaction_context.enabled_variants.clear()
    failed = simulate_battle(request)
    assert not failed.completed and failed.total_damage == 0
    assert failed.final_state['reactions']['context']['verdant_dew'] == 1


def test_direct_reaction_ignores_action_aura_units_unless_per_hit():
    inherited = hit('cryo', reaction_damage=R.STELLAR_CONDUCT)
    explicit = hit('cryo', reaction_damage=R.STELLAR_CONDUCT,
                   timing={'hit_applications': {0: AttachmentConfig(aura_units=1)}})
    _, out = run([inherited], variants={R.STELLAR_CONDUCT})
    assert not [e for e in out.logs if e.kind == 'aura']
    _, out = run([explicit], variants={R.STELLAR_CONDUCT})
    assert [e.details['aura_units'] for e in out.logs if e.kind == 'aura'] == [1]


def test_direct_reaction_skips_ordinary_damage_observers(monkeypatch):
    calls = []
    registration = characters()['escoffier']
    hooks = replace(registration.hooks(),
        after_hit=lambda *args: calls.append('ordinary'),
        on_party_damage=lambda *args: calls.append('ordinary_party'),
        on_reaction_damage=lambda *args: calls.append('reaction'))
    monkeypatch.setitem(characters(), 'escoffier', replace(registration, hooks_loader=lambda: hooks))
    result = calculate_action(ActionRequest(party=[dict(character=load_character('escoffier'))],
        action=Skill(name='direct', multiplier=100, element='dendro', reaction_damage=R.LUNAR_BLOOM)))
    assert result.damages and calls == ['reaction']


def test_vodyanitsa_shares_modifier_service_no_double_charge_and_lifecycle():
    state = VodyanitsaState(song_active=True, lead_remaining=25, chorus_remaining=10, c2_active=True)
    steps = [hit('cryo', damage_type='skill'), Swap(actor='furina', frames=0), hit('anemo'), Wait(frames=181)]
    b, out = run(steps, variants={R.STELLAR_SWIRL}, character_states={VODY: state}, party=[
        dict(character='escoffier'), dict(character='furina'),
        dict(character='vodyanitsa', constellation=6, buffs=[Buff(name='HP', flat_hp=50000)])])
    final = b.world.character_states[VODY]
    assert final.lead_remaining == 22  # initial Cryo skill + two stellar hits
    assert final.chorus_remaining == 8
    assert not final.vortex_present and final.vortex_afterglow
    assert b.elements.effects.vortex is None
    assert all(s['expires'] == 720 for s in b.elements.effects.radiance.values())
    assert all(e.details['reaction_damage']['contributions'][0]['modifiers']['additive_base_damage'] == 6500
               for e in reaction_damage(out))


def test_vodyanitsa_does_not_enable_stellar_swirl_by_herself():
    _, out = run([hit('cryo'), hit('anemo')], party=[dict(character='vodyanitsa')])
    assert reactions(out) == ['swirl']


def test_external_reaction_and_stellar_damage_remain_notification_only():
    _, out = run([Wait(frames=1)], party=[dict(character='vodyanitsa')], external_events=[
        ScheduledEvent(frame=0, event=ReactionEvent(source_id=VODY, reaction=R.STELLAR_SWIRL, elements=['cryo', 'anemo'])),
        ScheduledEvent(frame=0, event=StellarDamageEvent(source_id=VODY, base_damage=10000))])
    assert out.total_damage == 0
    assert not reaction_damage(out)
    assert not out.final_state['reactions']['vortex']


def test_registered_capability_provider_and_input_roundtrip(monkeypatch):
    registration = characters()['escoffier']
    hooks = replace(registration.hooks(), reaction_capabilities=lambda request: [ReactionContext(
        enabled_variants={R.LUNAR_CHARGED}, moonsign_members={ESCO})])
    monkeypatch.setitem(characters(), 'escoffier', replace(registration, hooks_loader=lambda: hooks))
    b, out = run([hit('hydro'), hit('electro'), Wait(frames=9)])
    assert reactions(out) == ['lunar_charged']
    assert b.elements.effects.context.moonsign_level == 1
    config = b.config
    config.party[0].buffs.append(Buff(name='reaction', reaction_modifiers=[ReactionModifier(
        reactions={R.LUNAR_CHARGED}, damage_bonus=25, base_damage_bonus=10, crit_damage=60, elevation=20)]))
    assert BattleRequest.model_validate_json(config.model_dump_json()).model_dump() == config.model_dump()


def test_logging_does_not_change_rng_states_or_contribution_totals():
    request = battle([hit('hydro', units=4), Swap(actor='furina', frames=0), hit('electro', units=4), Wait(frames=300)],
        party=[dict(character='escoffier'), dict(character='furina')], variants={R.LUNAR_CHARGED}, seed=9).config
    logged = simulate_battle(request)
    request.detailed_log = False
    quiet = simulate_battle(request)
    assert quiet.completed
    assert quiet.total_damage == logged.total_damage
    assert quiet.final_state == logged.final_state
    assert quiet.damage_by_character == logged.damage_by_character
    assert quiet.reaction_outputs == logged.reaction_outputs
    assert sum(quiet.damage_by_character.values()) == pytest.approx(quiet.total_damage)


@pytest.mark.parametrize('lunar', [False, True])
def test_ec_snapshots_mastery_but_lunar_cloud_reads_current_stats(lunar):
    b, out = run([hit('hydro', units=4), hit('electro', units=4)],
                 variants={R.LUNAR_CHARGED} if lunar else set())
    b.advance(10)
    first = reaction_damage(out)[0].details['amount']
    b.world.party[0].buffs.append(Buff(name='late EM', elemental_mastery=1000))
    b.advance(136 if lunar else 71)
    second = reaction_damage(out)[1].details['amount']
    assert second / first == pytest.approx(3 if lunar else 1)


def test_lunar_contributors_depart_after_gauge_consumption():
    b, out = run([hit('hydro', units=.1), Swap(actor='furina', frames=0), hit('hydro', units=4),
                  Swap(actor='vodyanitsa', frames=0), hit('electro', units=4), Wait(frames=136)],
        party=[dict(character='escoffier'), dict(character='furina'), dict(character='vodyanitsa')],
        variants={R.LUNAR_CHARGED})
    ticks = reaction_damage(out)
    assert set(ticks[0].details['attribution']) == {str(ESCO), str(FURI), str(VODY)}
    assert set(ticks[1].details['attribution']) == {str(FURI), str(VODY)}


def test_cloud_refresh_invalidates_old_expiry_without_resetting_damage_timer():
    b, out = run([hit('hydro', units=4), hit('electro', units=4), Wait(frames=300),
                  hit('hydro', units=4), Wait(frames=100)], variants={R.LUNAR_CHARGED})
    assert b.elements.effects.cloud['expires'] == 630
    assert [e.frame for e in reaction_damage(out)] == [9, 135, 261, 387]
    b.advance(630)
    assert b.elements.effects.cloud is None


def test_moondrift_harmony_refresh_invalidates_original_expiry():
    b, out = run([hit('hydro', units=4), hit('geo'), Wait(frames=500), hit('geo'), hit('geo'), Wait(frames=60)],
                 variants={R.LUNAR_CRYSTALLIZE})
    assert b.elements.effects.moondrift['expires'] == 1040
    assert len(reaction_damage(out)) == 3
    b.advance(1040)
    assert b.elements.effects.moondrift is None


def test_moonsign_latest_cast_replaces_stronger_and_is_separate_from_capability():
    request = BattleRequest(party=[dict(character='escoffier', buffs=[Buff(name='high ATK', flat_attack=4000)]),
                                  dict(character='furina')],
        reaction_context=ReactionContext(moonsign_level=2), rotations=[Rotation(steps=[
            hit('cryo', units=0, damage_type='skill'), Swap(actor='furina', frames=0),
            hit('hydro', units=0, damage_type='burst')])])
    b = Battle(request)
    out = b.run()
    assert out.completed, out.error
    assert not b.elements.effects.context.enabled_variants
    modifiers = resolve_member_snapshot(b.world, 0).totals['reaction_modifiers']
    assert len(modifiers) == 1
    assert 0 < modifiers[0].damage_bonus < .36
    b.advance(1200)
    assert not resolve_member_snapshot(b.world, 0).totals.get('reaction_modifiers')


def test_prepare_consumable_reaction_modifiers_is_atomic_and_single_commit():
    b, _ = run([], party=[dict(character='vodyanitsa', buffs=[Buff(name='HP', flat_hp=50000)])],
        character_states={VODY: VodyanitsaState(song_active=True, vortex_present=True, lead_remaining=2)})
    damage = build_reaction_request(b.world, R.STELLAR_SWIRL, 'anemo', {VODY}, coefficient=.75)
    prepared = prepare_reaction_damage(b.world, damage)
    assert b.world.character_states[VODY].lead_remaining == 2
    from gi_simulator.models.actions import ActionEffects
    effects = ActionEffects()
    prepared.commit(b.world, effects)
    assert b.world.character_states[VODY].lead_remaining == 1
    with pytest.raises(ValueError, match='already committed'):
        prepared.commit(b.world, effects)


def test_multiple_off_field_contributors_consume_chorus_pool_only_once():
    b, out = run([hit('cryo'), Swap(actor='furina', frames=0), hit('cryo'),
                  Swap(actor='vodyanitsa', frames=0), hit('anemo')], variants={R.STELLAR_SWIRL}, party=[
        dict(character='escoffier'), dict(character='furina'), dict(character='vodyanitsa')],
        character_states={VODY: VodyanitsaState(song_active=True, lead_remaining=2, chorus_remaining=2)})
    state = b.world.character_states[VODY]
    assert state.lead_remaining == 1 and state.chorus_remaining == 1
    assert len(reaction_damage(out)[0].details['attribution']) == 3


def test_skirk_stellar_conduct_uses_existing_150_frame_rift_gate():
    _, locked = run([hit('electro'), hit('cryo'), hit('electro'), hit('cryo'), Wait(frames=150),
                     hit('electro'), hit('cryo')], party=[dict(character='skirk')], variants={R.STELLAR_CONDUCT})
    assert locked.final_state['characters'][str(SKIRK)]['void_rifts'] == 1
    _, out = run([hit('electro'), hit('cryo'), hit('electro'), hit('cryo'), Wait(frames=151),
                  hit('electro'), hit('cryo')], party=[dict(character='skirk')], variants={R.STELLAR_CONDUCT})
    assert out.final_state['characters'][str(SKIRK)]['void_rifts'] == 2


def test_complete_battle_result_json_roundtrip_including_ranked_logs():
    from gi_simulator import BattleResult
    _, result = run([hit('cryo'), hit('anemo'), Wait(frames=181)], variants={R.STELLAR_SWIRL})
    restored = BattleResult.model_validate_json(result.model_dump_json())
    assert restored.model_dump() == result.model_dump()


def test_moonridge_dew_counts_separately_and_is_consumed_last():
    from gi_simulator.models.reactions import ReactionContext
    context = ReactionContext(verdant_dew=1, moonridge_dew=2)
    assert context.dew == 3
    request = BattleRequest(party=[dict(character='lauma'), dict(character='xingqiu')],
                            reaction_context=context, rotations=[Rotation(steps=[ActionCommand(action='skill_hold')])])
    from gi_simulator.battle.runtime import Battle
    b = Battle(request)
    b.run()
    final = b.elements.effects.context
    assert (final.verdant_dew, final.moonridge_dew) == (0, 0)


def test_seeds_of_deceit_never_burst_or_transform_and_can_be_absorbed():
    # 奈芙尔突破一的引擎接口：现有核心转为诳言之核，窗口内月绽放直接生成诳言之核；不迸发、不能超绽放，只能被吸收。
    def at(frame, command):
        command.start_frame = frame
        return command
    steps = [hit('dendro', units=4), hit('hydro'), at(60, hit('electro')), at(90, hit('hydro')),
             at(200, hit('hydro')), Wait(frames=400)]
    b = battle(steps, variants={R.LUNAR_BLOOM})
    effects = b.elements.effects
    absorbed = []
    b.schedule(40, lambda: effects.deceive_cores(ESCO, 120))
    b.schedule(150, lambda: absorbed.append(effects.absorb_cores(ESCO, 1)))
    out = b.run()
    assert out.completed, out.error
    creates = [e for e in out.logs if e.kind == 'reaction_construct' and e.details.get('operation') == 'create']
    # 第 0 帧的核心被转化；第 90 帧（窗口内）的月绽放生成诳言之核，第 200 帧（窗口外）恢复普通草原核。
    assert [e.details['deceit'] for e in creates] == [False, True, False]
    assert absorbed == [1]
    assert 'hyperbloom' not in reactions(out)
    # 只有窗口外生成的普通草原核会迸发。
    assert len(reaction_damage(out, 'bloom')) == 1


def test_verdant_dew_speed_hook_shortens_dew_interval(monkeypatch):
    from types import SimpleNamespace
    import gi_simulator.skills.runtime as runtime
    b = battle([Wait(frames=0)])
    assert b.elements.effects.dew_interval() == 150
    fast = SimpleNamespace(verdant_dew_speed=lambda world: .25)
    monkeypatch.setattr(runtime, 'party_handlers', lambda world, hook=None, **_: iter([fast]))
    assert b.elements.effects.dew_interval() == 120  # 奈芙尔四命：获取速度 +25%


def test_add_verdant_dew_caps_at_three():
    b = battle([Wait(frames=0)])
    effects = b.elements.effects
    assert [effects.add_verdant_dew(ESCO) for _ in range(4)] == [True, True, True, False]
    assert effects.context.verdant_dew == 3
