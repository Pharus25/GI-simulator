"""蓝砚：固定数据、凤缕护盾与元素转化、翦月环、突破天赋、命座及按帧战斗的验收用例。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.lanyan import actions as ly
from gi_simulator.skills.lanyan.definition import DEFINITION
from gi_simulator.skills.lanyan.mechanics import build_effects
from gi_simulator.skills.lanyan.models import LanyanInputs, LanyanState
from gi_simulator.skills.lanyan.validation import validate_data

ID = 10000108
BENNETT = 10000032
FIXTURES = Path(__file__).with_name('fixtures') / 'lanyan'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['lanyan']


LEVELS = {0: 20, 3: 60, 6: 90}  # 突破阶段对应的等级


def lanyan(ascension):
    return load_character('lanyan', level=LEVELS[ascension], ascension=ascension)


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


# ---- 数据与显式接口 -----------------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('lanyan')
    assert registration.energy_max == 60 and registration.constellation_id == 10801
    resolve(registration.validate_data)(None)


@pytest.mark.parametrize('key', list(DEFINITION.components))
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    combat, name, _, _ = DEFINITION.components[key].rule
    skill = DEFINITION.damage(key, level)
    ratio = .5 if key == 'ring_absorbed' else 1
    assert skill.multiplier == pytest.approx(param(combat, name, level) * ratio)
    assert skill.element == Element.ANEMO


@pytest.mark.parametrize('part, old, new', [
    ('passive1', '50%', '60%'), ('passive2', '309%', '310%'), ('combat2', '回旋两次', '回旋三次')])
def test_validation_rejects_changed_assumptions(tmp_path, part, old, new):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/lanyan.json'
    data = json.loads(path.read_text())
    data[part]['description'] = data[part]['description'].replace(old, new)
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match=part):
        validate_data(tmp_path)


def request(cons=0, ascension=6, state=None):
    party = [PartyMember(character=lanyan(ascension), constellation=cons),
             PartyMember(character=load_character('bennett'))]
    return ActionRequest(action=ly.cast_skill(), party=party, character_states={ID: state or LanyanState()})


def run(r, action, *, active=0, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': active, 'hit': True,
                                        **kwargs})
    return r, build_effects(r)


def full_shield(r, level=10):
    return param('combat2', 'param2', level) * resolve_member_stats(r, 0)['attack'] + param('combat2', 'param3', level)


def test_explicit_skill_shield_and_absorption():
    r, effects = run(request(), ly.cast_skill(), active=1)
    shield, = effects.emitted_events
    state = r.character_states[ID]
    assert state.leap_back and state.absorbed is None and state.skill_level == 10
    assert shield.element == 'anemo' and shield.protects == 'active' and shield.target_id == BENNETT
    assert shield.duration == 12.5 and shield.absorption == pytest.approx(full_shield(r))
    assert not effects.damages
    # 突破一：接触火元素时转化护盾；未突破时不转化。三命战技 +3 级。
    pyro = {ID: LanyanInputs(absorb='pyro')}
    r, effects = run(request(cons=3), ly.cast_skill(), character_inputs=pyro)
    assert effects.emitted_events[0].element == 'pyro' and r.character_states[ID].absorbed == 'pyro'
    assert effects.emitted_events[0].absorption == pytest.approx(full_shield(r, 13))
    r, effects = run(request(ascension=0), ly.cast_skill(), character_inputs=pyro)
    assert effects.emitted_events[0].element == 'anemo' and r.character_states[ID].absorbed is None
    # 延后接触（按帧战斗）：只重置状态。
    r, effects = run(request(state=LanyanState(leap_back=True, absorbed='hydro')), ly.cast_skill(),
                     character_inputs={ID: LanyanInputs(defer_contact=True)})
    assert not effects.emitted_events and not r.character_states[ID].leap_back and r.character_states[ID].absorbed is None


@pytest.mark.parametrize('cons, ascension, absorbed, expected', [
    (0, 6, None, ['anemo'] * 3),
    (0, 6, 'hydro', ['anemo', 'hydro'] * 3),
    (1, 6, 'hydro', ['anemo', 'hydro'] * 6),
    (1, 6, None, ['anemo'] * 3),
    (1, 0, 'hydro', ['anemo'] * 3),
])
def test_ring_segments_by_absorption_and_c1(cons, ascension, absorbed, expected):
    r = request(cons, ascension, LanyanState(leap_back=True, absorbed=absorbed))
    r, effects = run(r, ly.cast_ring())
    assert [d.element.name.lower() for d in effects.damages] == expected
    ring = param('combat2', 'param1')
    assert [d.multiplier for d in effects.damages] == pytest.approx(
        [ring if e == 'anemo' else ring / 2 for e in expected])
    assert all(d.damage_type == 'skill' for d in effects.damages)
    assert not r.character_states[ID].leap_back
    with pytest.raises(ValueError, match='requires the leap'):
        build_effects(r)


def test_a4_flat_damage_uses_mastery_at_cast_and_c4_buffs_party_immediately():
    r = request(cons=4, state=LanyanState(leap_back=True, absorbed='pyro'))
    mastery = resolve_member_stats(r, 0)['elemental_mastery']
    r = r.model_copy(update={'action': ly.cast_ring()})
    result = calculate_action(r)
    anemo, pyro = result.damages[:2]
    assert anemo.breakdown.additive_base_damage == pytest.approx(3.09 * mastery)
    assert pyro.breakdown.additive_base_damage == pytest.approx(3.09 * mastery)  # 转化元素段同样全额（gcsim）
    no_a4 = request(cons=4, ascension=3, state=LanyanState(leap_back=True))
    assert calculate_action(no_a4.model_copy(update={'action': ly.cast_ring()})).damages[0].breakdown \
        .additive_base_damage == 0
    r = r.model_copy(update={'action': ly.cast_burst()})
    result = calculate_action(r)
    assert len(result.damages) == 3
    assert result.damages[0].breakdown.additive_base_damage == pytest.approx(7.74 * mastery)
    after = apply_action_result(r, result)
    assert after.character_states[ID].burst_mastery == pytest.approx(mastery)
    for index in (0, 1):
        assert resolve_member_stats(after, index)['elemental_mastery'] == pytest.approx(
            resolve_member_stats(r, index)['elemental_mastery'] + 60)
    _, effects = run(request(cons=4), ly.cast_burst())
    assert len(effects.immediate_effects) == 2 and effects.immediate_effects[0].duration == 12
    _, effects = run(request(cons=3), ly.cast_burst())
    assert not effects.immediate_effects and not effects.applied_effects


# ---- 按帧战斗 ---------------------------------------------------------------------------------

def battle(steps, *, cons=0, partner='bennett', ascension=6):
    party = [PartyMember(character=lanyan(ascension), constellation=cons),
             PartyMember(character=load_character(partner))]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full',
                                        damage_mode='expected'))
    assert out.completed, out.error
    return out


def act(action, **kwargs):
    return ActionCommand(action=action, **kwargs)


def logs(out, kind, actor=None):
    return [e for e in out.logs if e.kind == kind and (actor is None or e.actor == actor)]


def starts(out, actor=ID):
    return [(e.frame, e.details['action']) for e in logs(out, 'action_start', actor) if not e.details.get('background')]


def own_damage(out):
    return [(e.frame, e.details['element']) for e in logs(out, 'damage', ID) if e.details.get('reaction') is None]


def test_skill_leap_ring_from_normal_keeps_combo_and_particles():
    out = battle([act('skill'), act('normal'), act('normal'), Wait(frames=200)])
    assert starts(out) == [(0, 'skill'), (33, 'ring'), (70, 'normal_attack_1')]
    shield, = logs(out, 'shield', ID)
    assert shield.frame == 18 and shield.details['element'] == 'anemo' and shield.details['expires'] == 18 + 750
    assert own_damage(out) == [(71, 'anemo'), (81, 'anemo'), (95, 'anemo'), (118, 'anemo')]
    spawn, = logs(out, 'particles_spawn', ID)
    assert spawn.frame == 71 and spawn.details['count'] == 3 and spawn.details['element'] == 'anemo'
    cooldown = next(e for e in logs(out, 'cooldown', ID) if e.details['action'] == 'skill')
    assert cooldown.details['ready_frame'] == 4 + 960
    # 腾跃第 73 帧结束：之后的普攻是普通的第一段，战技仍在冷却。
    out = battle([act('skill'), Wait(frames=80), act('normal'), Wait(frames=40)])
    assert [a for _, a in starts(out)][-1] == 'normal_attack_1'
    assert [e.frame for e in logs(out, 'lanyan_leap_end', ID)] == [73]


def test_skill_key_throws_ring_without_using_a_charge():
    out = battle([act('skill'), act('skill'), Wait(frames=100)])
    assert [a for _, a in starts(out)] == ['skill', 'ring']
    assert len([e for e in logs(out, 'cooldown', ID) if e.details['action'] == 'skill']) == 1


@pytest.mark.parametrize('cons', [0, 1])
def test_pyro_absorption_converts_shield_and_adds_ring_segments(cons):
    steps = [Swap(actor='bennett'), act('skill'), Swap(actor='lanyan'), act('skill'), act('normal'), Wait(frames=120)]
    out = battle(steps, cons=cons)
    skill = next(f for f, a in starts(out) if a == 'skill')
    shield, = logs(out, 'shield', ID)
    assert shield.frame == skill + 18 and shield.details['element'] == 'pyro'
    ring = next(f for f, a in starts(out) if a == 'ring')
    hits = [(f - ring, e) for f, e in own_damage(out)]
    expected = [(38, 'anemo'), (38, 'pyro')] + ([(38, 'anemo'), (38, 'pyro')] if cons else []) + \
        [(62, 'anemo'), (62, 'pyro')] + ([(64, 'anemo'), (64, 'pyro')] if cons else []) + \
        [(85, 'anemo'), (85, 'pyro')] + ([(90, 'anemo'), (90, 'pyro')] if cons else [])
    assert hits == expected
    # 风元素与转化元素各自独立的标准附着冷却：每组第 1、4 次命中附着。
    auras = [(e.frame - ring, e.details['element']) for e in logs(out, 'aura', ID)]
    applied = [(f, e) for f, e in auras if f >= 0]
    if cons:
        assert applied == [(38, 'anemo'), (38, 'pyro'), (64, 'anemo'), (64, 'pyro')]
    else:
        assert applied == [(38, 'anemo'), (38, 'pyro')]
    assert len(logs(out, 'particles_spawn', ID)) == 1


def test_no_absorption_without_a1():
    steps = [Swap(actor='bennett'), act('skill'), Swap(actor='lanyan'), act('skill'), act('normal'), Wait(frames=120)]
    out = battle(steps, cons=1, ascension=0)
    assert logs(out, 'shield', ID)[0].details['element'] == 'anemo'
    assert {e for _, e in own_damage(out)} == {'anemo'} and len(own_damage(out)) == 3


def test_c2_restores_shield_from_active_normal_hits_every_two_seconds():
    combo = [act('normal') for _ in range(4)]
    steps = [act('skill'), Wait(frames=40), Swap(actor='bennett'), act('normal', incoming_damage=3000), *combo,
             *combo, Wait(frames=30)]
    out = battle(steps, cons=2)
    first, *restored = logs(out, 'shield', ID)
    full = first.details['absorption']
    damage, = logs(out, 'shield_damage', ID)
    # 受击在同一帧的命中之后结算：这一击的恢复发生在受伤之前，下一次（2 秒后）才恢复受损部分，至多到完整吸收量。
    assert restored[0].frame == damage.frame and restored[0].details['absorption'] == pytest.approx(full)
    damaged = damage.details['current_hp']
    assert damaged + .4 * full < full and len(restored) == 3
    assert restored[1].details['absorption'] == pytest.approx(damaged + .4 * full)
    assert restored[2].details['absorption'] == pytest.approx(full)
    assert all(r.details['expires'] == first.details['expires'] for r in restored)
    assert all(b.frame - a.frame >= 120 for a, b in zip(restored, restored[1:]))
    assert not logs(battle(steps, cons=1), 'shield', ID)[1:]


def test_c4_mastery_and_c6_two_charges():
    out = battle([act('burst'), Wait(frames=60)], cons=4)
    burst = [e for e in logs(out, 'damage', ID)]
    assert [e.frame for e in burst] == [30, 46, 51]
    out = battle([act('skill'), Wait(frames=80), act('skill'), Wait(frames=80)], cons=6)
    assert [a for _, a in starts(out)] == ['skill', 'skill']
    with pytest.raises(AssertionError, match='cooldown'):
        battle([act('skill'), Wait(frames=80), act('skill'), Wait(frames=80)], cons=5)


def test_skill_hold_delays_dash_contact_cooldown_and_recovery():
    # gcsim skill[hold=N]：接触、护盾、冷却开始与衔接帧整体推迟 N 帧（至多 610）。
    out = battle([act('skill[hold=30]'), act('normal'), Wait(frames=200)])
    assert starts(out) == [(0, 'skill'), (63, 'ring')]
    shield, = logs(out, 'shield', ID)
    assert shield.frame == 18 + 30
    cooldown = next(e for e in logs(out, 'cooldown', ID) if e.details['action'] == 'skill')
    assert cooldown.details['ready_frame'] == 4 + 30 + 960
    out = battle([act('skill[hold=9999]'), Wait(frames=700)])
    shield, = logs(out, 'shield', ID)
    assert shield.frame == 18 + 610
