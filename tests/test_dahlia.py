"""塔利雅：固定数据、西风之眷与圣眷护盾、祝颂、突破天赋、命座及按帧战斗的验收用例。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.dahlia import actions as d
from gi_simulator.skills.dahlia.definition import DEFINITION
from gi_simulator.skills.dahlia.mechanics import expire_dahlia
from gi_simulator.skills.dahlia.models import DahliaInputs, DahliaState
from gi_simulator.skills.dahlia.validation import validate_data

ID = 10000115
XQ = 10000025
FIXTURES = Path(__file__).with_name('fixtures') / 'dahlia'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['dahlia']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


# ---- 数据与显式接口 -----------------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('dahlia')
    assert registration.energy_max == 60 and registration.constellation_id == 11501
    resolve(registration.validate_data)(None)


@pytest.mark.parametrize('key', list(DEFINITION.components))
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    combat, name, _, _ = DEFINITION.components[key].rule
    skill = DEFINITION.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    assert skill.element == (Element.HYDRO if key in ('skill', 'burst') else Element.NONE)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/dahlia.json'
    data = json.loads(path.read_text())
    data['passive1']['description'] = data['passive1']['description'].replace('2层', '3层')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive1'):
        validate_data(tmp_path)


def request(cons=0):
    party = [PartyMember(character=load_character('dahlia'), constellation=cons),
             PartyMember(character=load_character('xingqiu'))]
    return ActionRequest(action=d.cast_skill(), party=party, character_states={ID: DahliaState()})


def step(r, action, *, caster=0, active=None, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': caster,
                                        'active_index': caster if active is None else active, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def effects_of(r, action, *, caster=0, active=None, **kwargs):
    """同一请求的动作效果（含 ``emitted_events``）：在副本上直接执行规则。"""
    from gi_simulator.skills.dahlia.mechanics import build_effects
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': caster,
                                        'active_index': caster if active is None else active, **kwargs})
    return build_effects(r)


def shield_absorption(r, level):
    hp = resolve_member_stats(r, 0)['hp']
    return param('combat3', 'param3', level) * hp + param('combat3', 'param2', level)


def test_explicit_burst_grants_favor_shield_and_resets_benison():
    r = request()
    r.character_states[ID].benison, r.character_states[ID].benison_generated = 2, 3
    after, result = step(r, d.cast_burst(), active=1)
    state = after.character_states[ID]
    assert state.favor and state.shield_active and state.benison == state.benison_generated == 0
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param1'))
    assert [(e.key, e.duration) for e in result.state_events] == [('dahlia.favor', 12)]
    shield, = effects_of(r, d.cast_burst(), active=1).emitted_events
    assert shield.element == 'hydro' and shield.protects == 'active' and shield.target_id == XQ
    assert shield.duration == 12 and shield.absorption == pytest.approx(shield_absorption(r, 10))
    # 三命爆发 +3 级；四命西风之眷与护盾延长 3 秒。
    after, _ = step(request(4), d.cast_burst())
    assert after.character_states[ID].burst_level == 13
    shield, = effects_of(request(4), d.cast_burst()).emitted_events
    assert shield.duration == 15 and shield.absorption == pytest.approx(shield_absorption(r, 13))
    assert not expire_dahlia(after, 'favor').character_states[ID].favor


def test_deferred_favor_and_regenerated_shield_with_c2():
    r = request(2)
    inputs = {ID: DahliaInputs(defer_favor=True)}
    assert not effects_of(r, d.cast_burst(), character_inputs=inputs).emitted_events
    after, _ = step(r, d.cast_burst(), character_inputs=inputs)
    assert not after.character_states[ID].favor
    assert len(effects_of(after, d.DEFINITION.action('favor')).emitted_events) == 1
    after, _ = step(after, d.DEFINITION.action('favor'))
    assert after.character_states[ID].favor
    # 没有祝颂时不能重新唤出护盾。
    assert not effects_of(after, d.DEFINITION.action('shield_regen')).emitted_events
    after.character_states[ID].benison = 2
    assert len(effects_of(after, d.DEFINITION.action('shield_regen'), active=1).emitted_events) == 1
    after, result = step(after, d.DEFINITION.action('shield_regen'), active=1)
    state = after.character_states[ID]
    assert state.benison == 1 and state.c2_active
    assert ('dahlia.c2', 12) in [(e.key, e.duration) for e in result.state_events]
    # 二命只作用于受圣眷护盾庇护的当前场上角色，且护盾存在时才生效。
    assert resolve_member_stats(after, 1)['shield_strength'] == pytest.approx(.25)
    assert resolve_member_stats(after, 0)['shield_strength'] == 0
    after.character_states[ID].shield_active = False
    assert resolve_member_stats(after, 1)['shield_strength'] == 0
    assert not expire_dahlia(after, 'c2').character_states[ID].c2_active


# ---- 按帧战斗 ---------------------------------------------------------------------------------

def battle(steps, *, cons=0, partner='xingqiu', third=None):
    names = ['dahlia', partner] + ([third] if third else [])
    party = [PartyMember(character=load_character(n), constellation=cons if n == 'dahlia' else 0) for n in names]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full',
                                        damage_mode='expected'))
    assert out.completed, out.error
    return out


def act(action, **kwargs):
    return ActionCommand(action=action, **kwargs)


def logs(out, kind, actor=None):
    return [e for e in out.logs if e.kind == kind and (actor is None or e.actor == actor)]


def final(out):
    return out.final_state['characters'][str(ID)]


def burst_start(out):
    return next(e.frame for e in logs(out, 'action_start', ID) if e.details.get('action') == 'burst')


def test_favor_and_first_shield_arrive_31_frames_after_cast_and_end_together():
    out = battle([act('burst'), Wait(frames=800)])
    start = burst_start(out)
    shield, = logs(out, 'shield')
    assert shield.frame == start + 31 and shield.details['element'] == 'hydro'
    assert shield.details['expires'] == start + 31 + 720
    end, = logs(out, 'shield_end')
    assert end.details['reason'] == 'expired' and end.frame == start + 31 + 720
    assert [e.frame for e in logs(out, 'state_expire', ID) if e.details['key'] == 'dahlia.favor'] == [end.frame]
    assert final(out)['favor'] is False


def test_skill_hits_and_produces_three_hydro_particles():
    out = battle([act('skill'), Wait(frames=60)])
    spawn, = logs(out, 'particles_spawn', ID)
    assert spawn.details['count'] == 3 and spawn.details['element'] == 'hydro'
    damage, = logs(out, 'damage', ID)
    assert damage.frame == 27


def test_normal_hits_grant_benison_with_hit_gate_and_limit():
    # 塔利雅自己的普攻：第三段两击相隔 1 帧，第二击落在 0.05 秒的计数间隔内不计数，故每轮四段恰好计 4 次。
    combo = [act('normal') for _ in range(4)]
    out = battle([act('burst'), Wait(frames=40), *combo], cons=1)
    state = final(out)
    assert state['benison'] == state['benison_generated'] == 1 and state['normal_hits'] == 0
    energy = [e for e in logs(out, 'energy', ID) if e.details.get('reason') == '无瑕之引']
    assert len(energy) == 1
    # 重击不是普通攻击，不计数。
    out = battle([act('burst'), Wait(frames=40), act('charged_attack'), act('charged_attack')])
    assert final(out)['normal_hits'] == 0 and final(out)['benison_generated'] == 0
    # 每次西风之眷至多获得 4 层。
    out = battle([act('burst'), Wait(frames=40), *combo * 4, act('normal'), act('normal')], cons=1)
    state = final(out)
    assert state['benison_generated'] == 4 and state['normal_hits'] == 0
    assert len([e for e in logs(out, 'energy', ID) if e.details.get('reason') == '无瑕之引']) == 4


def test_broken_shield_regenerates_after_26_frames_with_c2_strength():
    steps = [act('burst'), Swap(actor='xingqiu'), *[act('normal') for _ in range(4)],
             act('normal', incoming_damage=1e7), act('normal', incoming_damage=100), Wait(frames=30)]
    out = battle(steps, cons=2)
    first, second = logs(out, 'shield')
    broken = next(e for e in logs(out, 'shield_end') if e.details['reason'] == 'broken')
    assert second.frame == broken.frame + 26 and not second.details['overwrite']
    assert second.details['expires'] == first.details['expires']
    assert final(out)['benison'] == final(out)['benison_generated'] - 1 and final(out)['c2_active']
    strengths = [e.details['shield_strength'] for e in logs(out, 'shield_damage')]
    assert strengths[0] == 0 and strengths[-1] == pytest.approx(.25)


def test_stack_gained_without_shield_regenerates_after_31_frames():
    steps = [act('burst'), Swap(actor='xingqiu'), Wait(frames=40), act('normal', incoming_damage=1e7),
             *[act('normal') for _ in range(4)], Wait(frames=40)]
    out = battle(steps)
    broken = next(e for e in logs(out, 'shield_end') if e.details['reason'] == 'broken')
    gained = next(e.frame for e in out.logs if e.kind == 'mechanism' and e.frame > broken.frame
                  and e.details['trace']['mechanism_id'] == 'character:dahlia.benison'
                  and e.details['trace']['status'] == 'triggered')
    regen = logs(out, 'shield')[-1]
    assert regen.frame == gained + 31 > broken.frame + 26
    assert final(out)['benison'] == 0


def test_a1_frozen_grants_two_stacks_once_per_eight_seconds():
    # 爆发的水元素 + 神里绫华的战技冻结；绫华爆发后塔利雅的战技再次冻结，仍在 8 秒内，不再获得。
    steps = [act('burst'), Wait(frames=40), Swap(actor='kamisatoayaka'), act('skill'), act('burst'), Wait(frames=30),
             Swap(actor='dahlia'), act('skill'), Wait(frames=120)]
    out = battle(steps, partner='kamisatoayaka')
    freezes = [e for e in out.logs if e.kind == 'reaction_event' and e.details['event'].get('reaction') == 'freeze']
    assert len(freezes) == 2 and freezes[1].frame - freezes[0].frame < 480
    assert final(out)['benison'] == final(out)['benison_generated'] == 2


def normal_gaps(out, actor):
    starts = [e.frame for e in logs(out, 'action_start', actor) if e.details.get('action', '').startswith('normal')]
    return [b - a for a, b in zip(starts, starts[1:])]


NORMAL_2_TO_3 = 24  # 行秋二段 → 三段的内置衔接帧


def expected_gap(frames, speed):
    factor = min(speed, .1 + (speed - .1) / 2)
    return frames - int(frames * factor)


@pytest.mark.parametrize('cons', [0, 6])
def test_a4_and_c6_attack_speed_for_active_member_during_favor(cons):
    steps = [act('burst'), Swap(actor='xingqiu'), act('normal'), act('normal'), act('normal')]
    out = battle(steps, cons=cons)
    hp = (logs(out, 'shield')[0].details['absorption'] - param('combat3', 'param2', 13 if cons >= 3 else 10)) / \
        param('combat3', 'param3', 13 if cons >= 3 else 10)
    speed = min(hp / 1000 * .5, 20) / 100 + (.1 if cons >= 6 else 0)
    assert speed > 0
    # gcsim 只在普通攻击状态中计入攻速：切人后的首段普攻不加速，在首段动画内开始的第二段起加速。
    assert normal_gaps(out, XQ) == [18, expected_gap(NORMAL_2_TO_3, speed)]
    # 西风之眷结束后不再提升。
    out = battle([act('burst'), Wait(frames=1000), Swap(actor='xingqiu'), act('normal'), act('normal'), act('normal')],
                 cons=cons)
    assert normal_gaps(out, XQ) == [18, NORMAL_2_TO_3]
