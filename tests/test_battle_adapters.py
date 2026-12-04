"""Regression coverage for shared state operations and timed extension boundaries."""
from types import SimpleNamespace

import pytest

from gi_simulator import (BattleRequest, Rotation, Wait, ActionCommand, ActionTiming, Skill,
                          StateEvent, simulate_battle, load_weapon, expire_furina, expire_vodyanitsa,
                          expire_splendor, switch_active_member)
from gi_simulator.battle.runtime import Battle
from gi_simulator.models.actions import FollowupAction


@pytest.mark.parametrize('character,key,field,window', [
    ('furina', 'burst_active', 'burst_active', 'burst'),
    ('vodyanitsa', 'vodyanitsa.song', 'song_active', 'song'),
])
def test_timed_and_explicit_expiry_share_cleanup_without_replacing_state(character, key, field, window):
    battle = Battle(BattleRequest(party=[dict(character=character, constellation=6)],
                                 rotations=[Rotation(steps=[Wait(frames=1)])]))
    owner = battle.ids[0]
    state = battle.world.character_states[owner]
    setattr(state, field, True)
    expire = expire_furina if character == 'furina' else expire_vodyanitsa
    explicit = expire(battle.world, window)
    assert getattr(state, field) and not getattr(explicit.character_states[owner], field)
    seen = []
    battle.state_event(StateEvent(source_id=owner, key=key, operation='refresh', duration=.1))
    battle.schedule(6, lambda: seen.append(getattr(state, field)))
    battle.advance(6)
    assert seen == [False]  # Same-frame expiry runs before the observer.
    assert battle.world.character_states[owner] is state
    assert state.model_dump() == explicit.character_states[owner].model_dump()


def test_timed_splendor_expiry_preserves_state_and_energy():
    battle = Battle(BattleRequest(party=[dict(character='furina', weapon=load_weapon('splendoroftranquilwaters'))],
                                 rotations=[Rotation(steps=[Wait(frames=1)])]))
    owner = battle.ids[0]
    equipment = battle.world.equipment_states[owner]
    state = equipment.effect('weapon:splendoroftranquilwaters')
    state.skill_stacks = 3
    energy = equipment.energy
    explicit = expire_splendor(battle.world, owner, 'skill')
    assert state.skill_stacks == 3
    battle.state_event(StateEvent(source_id=owner, key='splendor.skill_stacks', operation='refresh', duration=.1))
    battle.advance(6)
    assert equipment.effect('weapon:splendoroftranquilwaters') is state
    assert state.skill_stacks == 0 and equipment.energy == energy
    assert equipment.model_dump() == explicit.equipment_states[owner].model_dump()


def test_switch_keeps_live_state_references_and_public_switch_copies():
    battle = Battle(BattleRequest(party=[dict(character='furina'), dict(character='escoffier')],
                                 rotations=[Rotation(steps=[Wait(frames=1)])]))
    world = battle.world
    state = world.character_states[battle.ids[0]]
    copied, _ = switch_active_member(world, 1)
    assert copied.active_index == 1 and world.active_index == 0
    battle.timeline.swap(battle.ids[1])
    assert battle.world is world and world.active_index == 1
    assert world.character_states[battle.ids[0]] is state


def test_unknown_timed_effects_fail_instead_of_using_another_character_rules():
    battle = Battle(BattleRequest(party=[dict(character='escoffier')],
                                 rotations=[Rotation(steps=[Wait(frames=1)])]))
    followup = FollowupAction(source_id=battle.ids[0], skill=Skill(name='unknown', multiplier=10, element='cryo'),
                              reason='test', phase='after_cast')
    with pytest.raises(ValueError, match='No timed follow-up adapter'):
        battle.timeline.followup(SimpleNamespace(cursors={}), followup)
    battle.state_event(StateEvent(source_id=battle.ids[0], key='unknown', operation='refresh', duration=1 / 60))
    with pytest.raises(ValueError, match='No expiry adapter'):
        battle.advance(1)


@pytest.mark.parametrize('overrides,expected', [
    ({'icd_group': 'shared'}, [0, 30]),
    ({}, [0, 10, 20, 30]),
    ({'icd_group': 'shared', 'icd_frames': 0}, [0, 10, 20, 30]),
    ({'aura_units': 0}, []),
])
def test_attachment_defaults_and_group_overrides(overrides, expected):
    steps = [ActionCommand(action=Skill(name=f'hit{i}', multiplier=10, element='cryo'),
                           timing=ActionTiming(duration_frames=10, hit_frames=[0], **overrides)) for i in range(4)]
    result = simulate_battle(BattleRequest(party=[dict(character='escoffier')], rotations=[Rotation(steps=steps)]))
    assert result.completed, result.error
    assert [e.frame for e in result.logs if e.kind == 'aura'] == expected
    if expected:
        assert result.final_state['aura']['cryo']['units'] < .8


def test_attachment_cooldown_boundary_uses_elapsed_frames():
    steps = [ActionCommand(action=Skill(name='same', multiplier=10, element='cryo'), start_frame=frame,
                           timing=ActionTiming(duration_frames=0, hit_frames=[0])) for frame in (0, 149, 150)]
    result = simulate_battle(BattleRequest(party=[dict(character='escoffier')], rotations=[Rotation(steps=steps)]))
    assert result.completed, result.error
    assert [e.frame for e in result.logs if e.kind == 'aura'] == [0, 150]


def _with_charges(monkeypatch, count):
    import dataclasses
    from gi_simulator.battle import context
    original = context.load_adapter
    monkeypatch.setattr(context, 'load_adapter', lambda registration: dataclasses.replace(
        original(registration), charges=lambda ctx, key: count if key == 'skill' else 1))


def test_adapter_charges_recover_one_after_another(monkeypatch):
    _with_charges(monkeypatch, 3)
    skills = [ActionCommand(action='skill') for _ in range(4)]
    out = simulate_battle(BattleRequest(party=[dict(character='escoffier')], rotations=[Rotation(steps=skills)]))
    # Escoffier's skill: cooldown starts 22 frames in and lasts 900 frames; three charges
    # are spent at 0/32/64, recovering at 922, 1822 and 2722.
    assert not out.completed and 'ready at frame 922' in out.error
    late = simulate_battle(BattleRequest(party=[dict(character='escoffier')], rotations=[Rotation(steps=[
        *skills[:3], Wait(frames=1000), ActionCommand(action='skill'), ActionCommand(action='skill')])]))
    assert not late.completed and 'ready at frame 1822' in late.error


def test_adapter_charges_must_be_positive_integers(monkeypatch):
    _with_charges(monkeypatch, 0)
    out = simulate_battle(BattleRequest(party=[dict(character='escoffier')],
                                        rotations=[Rotation(steps=[ActionCommand(action='skill')])]))
    assert not out.completed and 'positive integer' in out.error


def test_adjust_timing_receives_next_category(monkeypatch):
    import dataclasses
    from gi_simulator.battle import context
    seen = []
    original = context.load_adapter

    def wrap(registration):
        adapter = original(registration)
        prev_adjust = adapter.adjust_timing

        def adjust(ctx, key, previous, timing, origins):
            seen.append((key, ctx.next_category))
            if prev_adjust is not None:
                prev_adjust(ctx, key, previous, timing, origins)
        return dataclasses.replace(adapter, adjust_timing=adjust)

    monkeypatch.setattr(context, 'load_adapter', wrap)
    out = simulate_battle(BattleRequest(
        party=[dict(character='escoffier')],
        rotations=[Rotation(steps=[ActionCommand(action='normal'), ActionCommand(action='jump')])]))
    assert out.completed, out.error
    assert seen == [('normal_attack_1', 'jump'), ('jump', '')]


def test_context_exposes_enemy_auras_and_frozen_until(monkeypatch):
    import dataclasses
    from gi_simulator.battle import context
    observed = []
    original = context.load_adapter

    def wrap(registration):
        adapter = original(registration)
        prev_after = adapter.after_hit

        def after_hit(ctx, execution):
            observed.append((ctx.frame, ctx.enemy_auras, ctx.frozen_until))
            if prev_after is not None:
                prev_after(ctx, execution)
        return dataclasses.replace(adapter, after_hit=after_hit)

    monkeypatch.setattr(context, 'load_adapter', wrap)
    steps = [
        ActionCommand(action=Skill(name='hydro_hit', multiplier=10, element='hydro'),
                      start_frame=0, timing=ActionTiming(duration_frames=0, hit_frames=[0])),
        ActionCommand(action=Skill(name='cryo_hit', multiplier=10, element='cryo'),
                      start_frame=10, timing=ActionTiming(duration_frames=0, hit_frames=[0])),
        ActionCommand(action=Skill(name='check_hit', multiplier=10, element='none'),
                      start_frame=20, timing=ActionTiming(duration_frames=0, hit_frames=[0])),
    ]
    out = simulate_battle(BattleRequest(party=[dict(character='escoffier')], rotations=[Rotation(steps=steps)]))
    assert out.completed, out.error
    # after_hit 在本命中的附着提交之后（gcsim 的伤害回调在 React 之后）。
    assert observed[0] == (0, ('hydro',), 0)
    assert observed[1][0] == 10 and 'frozen' in observed[1][1] and observed[1][2] > 10
    assert observed[2][0] == 20 and 'frozen' in observed[2][1] and observed[2][2] > 20


def test_run_effects_honors_caster_snapshot(monkeypatch):
    import dataclasses
    from gi_simulator import Buff, Healing
    from gi_simulator.battle import context
    from gi_simulator.models.actions import ActionEffects, AppliedEffect, HealingEffect
    original = context.load_adapter

    def wrap(registration):
        adapter = original(registration)
        captured = {}

        def sample_cast(ctx, execution):
            if execution.action.key == 'normal_attack_1':
                ctx.run_effects(ActionEffects(applied_effects=[AppliedEffect(
                    effect_id='test.temp_atk', source_id=ctx.owner, target='member', target_index=0,
                    buff=Buff(name='temp_atk', flat_attack=2000), duration=0.5)]), 'temp_atk')
                captured['snap'] = ctx.freeze_stats(execution)
                heal = HealingEffect(target='active', healing=Healing(name='snap_heal', multiplier=100))
                ctx.schedule(100, lambda: ctx.run_effects(ActionEffects(healings=[heal]), 'snap', snapshot=captured['snap']))
                ctx.schedule(100, lambda: ctx.run_effects(ActionEffects(healings=[heal]), 'live'))
            if adapter.sample_cast is not None:
                adapter.sample_cast(ctx, execution)
        return dataclasses.replace(adapter, sample_cast=sample_cast)

    monkeypatch.setattr(context, 'load_adapter', wrap)
    out = simulate_battle(BattleRequest(
        party=[dict(character='escoffier')],
        rotations=[Rotation(steps=[ActionCommand(action='normal'), Wait(frames=120)])],
    ))
    assert out.completed, out.error
    heals = [e.details['amount'] for e in out.logs if e.kind == 'healing' and e.frame == 100]
    assert len(heals) == 2 and heals[0] > heals[1] + 1500


def test_party_cooldown_reduction_stacks_additively_with_anemo_resonance(monkeypatch):
    import dataclasses
    from gi_simulator.battle import context
    original = context.load_adapter

    def wrap(registration):
        adapter = original(registration)
        if registration.key == 'escoffier':
            return dataclasses.replace(
                adapter,
                party_cooldown_reduction=lambda ctx, actor, key: 0.15 if key == 'skill' else 0.0,
            )
        return adapter

    monkeypatch.setattr(context, 'load_adapter', wrap)
    # 双风共鸣（-5%）+ 适配器（-15%）= -20% 冷却（爱可菲战技原 900 帧 -> 720 帧，起算 22 帧 -> ready 742）。
    out = simulate_battle(BattleRequest(
        party=[dict(character='escoffier'), dict(character='jean'), dict(character='kaedeharakazuha'), dict(character='zhongli')],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=30)])],
        log_mode='full',
    ))
    assert out.completed, out.error
    cd_log = next(e for e in out.logs if e.kind == 'cooldown' and e.details['action'] == 'skill')
    assert cd_log.details['ready_frame'] == 22 + 720


def test_party_cooldown_reduction_is_read_when_the_cooldown_starts(monkeypatch):
    # gcsim SetCDWithDelay 在冷却起算帧读取 CDReduction：起手时有、起算前消失的缩减不生效，反之生效。
    import dataclasses
    from gi_simulator.battle import context
    original = context.load_adapter

    def ready_frame(active_from, active_until):
        def wrap(registration):
            adapter = original(registration)
            if registration.key == 'escoffier':
                return dataclasses.replace(
                    adapter,
                    party_cooldown_reduction=lambda ctx, actor, key: (
                        0.15 if key == 'skill' and active_from <= ctx.frame < active_until else 0.0),
                )
            return adapter

        monkeypatch.setattr(context, 'load_adapter', wrap)
        out = simulate_battle(BattleRequest(
            party=[dict(character='escoffier'), dict(character='zhongli')],
            rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=30)])],
            log_mode='full',
        ))
        assert out.completed, out.error
        return next(e for e in out.logs if e.kind == 'cooldown' and e.details['action'] == 'skill').details['ready_frame']

    assert ready_frame(0, 10) == 22 + 900  # 起手时有缩减、第 22 帧起算前已结束
    assert ready_frame(10, 10**6) == 22 + 765  # 起手时没有、起算时已有
    assert ready_frame(0, 10**6) == 22 + 765
