"""迪卢克：固定数据、逆焰之刃三段、黎明与火元素附魔、突破四、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.diluc import actions as d
from gi_simulator.skills.diluc.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.diluc.mechanics import activate_c4, collect_buffs, expire_diluc
from gi_simulator.skills.diluc.models import DilucState
from gi_simulator.skills.diluc.validation import validate_data

ID = 10000016
FIXTURES = Path(__file__).with_name('fixtures') / 'diluc'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['diluc']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, state=None):
    level = {6: 90, 4: 70, 3: 60, 0: 20}[ascension]
    r = ActionRequest(action=d.cast_skill(), party=[
        PartyMember(character=load_character('diluc', level=level, ascension=ascension), constellation=cons),
        PartyMember(character=load_character('xingqiu'))])
    if state is not None:
        r.character_states[ID] = state
    return r


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def multipliers(result):
    return [x.breakdown.skill_multiplier for x in result.damages]


def bonus(result, i=0):
    return result.damages[i].breakdown.damage_bonus_multiplier


# ---- 数据与定义 -------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('diluc')
    assert registration.energy_max == 40 and registration.constellation_id == 1601
    assert set(registration.skill_casts) == {'skill_2', 'skill_3'}
    assert DEFINITION.talent_upgrades == {'combat2': 3, 'combat3': 5}
    resolve(registration.validate_data)(None)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', list(DEFINITION.components))
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    component = DEFINITION.components[key]
    combat, name, _, _ = component.rule
    skill = d.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    assert skill.element == (Element.NONE if combat == 'combat1' else Element.PYRO)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/diluc.json'
    data = json.loads(path.read_text())
    data['c6']['description'] = data['c6']['description'].replace('2次普通攻击', '3次普通攻击')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c6'):
        validate_data(tmp_path)


# ---- 逆焰之刃 -------------------------------------------------------------------------------

def test_skill_three_stages_and_window():
    r = request()
    stages = []
    for _ in range(4):
        r, result = step(r, d.cast_skill())
        stages.append(result.damages[0].breakdown.skill_multiplier)
        events = [(e.key, e.operation) for e in result.state_events]
        assert events[0] in (('diluc.skill_window', 'refresh'), ('diluc.skill_window', 'clear'))
    assert stages == [pytest.approx(param('combat2', p)) for p in ('param1', 'param2', 'param3', 'param1')]
    assert state(r).skill_stage == 1
    assert state(expire_diluc(r, 'skill_window')).skill_stage == 0
    with pytest.raises(ValueError, match='stage 3'):
        step(r, DEFINITION.action('skill_3'))
    with pytest.raises(ValueError, match='hold'):
        step(r, DEFINITION.action('skill_hold'))


def test_constellation_talent_levels():
    _, skill = step(request(3), d.cast_skill())
    assert skill.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param1', 13))
    _, burst = step(request(5), d.cast_burst())
    assert burst.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param1', 13))


# ---- 黎明与附魔 -----------------------------------------------------------------------------

def test_burst_hits_and_infusion_duration():
    r, result = step(request(), d.cast_burst())
    slash, dot, explosion = param('combat3', 'param1'), param('combat3', 'param2'), param('combat3', 'param3')
    assert multipliers(result) == [pytest.approx(v) for v in (slash, dot, dot, dot, dot)]
    assert state(r).infusion
    assert [(e.key, e.duration) for e in result.state_events] == [('diluc.infusion', 12)]
    _, full = step(request(), d.cast_burst(dot=8, explosion=True))
    assert multipliers(full) == [pytest.approx(v) for v in (slash, *[dot] * 8, explosion)]
    _, none = step(request(), d.cast_burst(dot=0))
    assert len(none.damages) == 1
    _, low = step(request(ascension=3), d.cast_burst())
    assert [e.duration for e in low.state_events] == [8]
    with pytest.raises(ValueError, match='dot in'):
        step(request(), d.cast_burst(dot=9))
    with pytest.raises(ValueError, match='parameters'):
        step(request(), DEFINITION.action('burst').model_copy(update={'params': {'ticks': 3}}))


def test_infusion_converts_basic_attacks_only():
    r = request()
    assert step(r, d.cast_normal_attack(1))[1].damages[0].breakdown is not None
    plain = step(r, d.cast_normal_attack(1))[1]
    r, _ = step(r, d.cast_burst())
    infused = step(r, d.cast_normal_attack(1))[1]
    assert infused.damages[0].expected > plain.damages[0].expected
    for action in (d.cast_charged_attack(), d.cast_charged_spin(), d.cast_low_plunge()):
        assert step(r, action)[1].damages[0].breakdown.damage_bonus_multiplier == pytest.approx(
            infused.damages[0].breakdown.damage_bonus_multiplier)
    expired = expire_diluc(r, 'infusion')
    assert step(expired, d.cast_normal_attack(1))[1].damages[0].expected == pytest.approx(plain.damages[0].expected)


def test_a4_pyro_bonus_during_infusion():
    r, _ = step(request(), d.cast_burst())
    buffs = collect_buffs(r, 0)
    assert [b.elemental_damage_bonus for b in buffs] == [{Element.PYRO: .2}]
    assert not collect_buffs(r, 1)
    low, _ = step(request(ascension=3), d.cast_burst())
    assert not collect_buffs(low, 0)
    assert not collect_buffs(expire_diluc(r, 'infusion'), 0)


# ---- 命座 ----------------------------------------------------------------------------------

def test_c1_requires_declared_enemy_hp():
    _, base = step(request(1), d.cast_skill())
    _, above = step(request(1, state=DilucState(c1_enemy_above_half=True)), d.cast_skill())
    _, c0 = step(request(0, state=DilucState(c1_enemy_above_half=True)), d.cast_skill())
    assert bonus(above) - bonus(base) == pytest.approx(.15)
    assert bonus(c0) == pytest.approx(bonus(base))


def test_c2_stacks_on_incoming_damage():
    r = request(2)
    r, first = step(r, d.cast_normal_attack(1), incoming_damage=100)
    assert state(r).c2_stacks == 1 and not state(r).c2_ready
    assert [(e.key, e.operation, e.duration) for e in first.state_events] == [
        ('diluc.c2', 'refresh', 10), ('diluc.c2_icd', 'activate', 1.5)]
    r, _ = step(r, d.cast_normal_attack(1), incoming_damage=100)
    assert state(r).c2_stacks == 1
    for expected in (2, 3, 3):
        r = expire_diluc(r, 'c2_icd')
        r, _ = step(r, d.cast_normal_attack(1), incoming_damage=100)
        assert state(r).c2_stacks == expected
    assert [b.attack_percent for b in collect_buffs(r, 0)] == [pytest.approx(.3)]
    assert state(expire_diluc(r, 'c2')).c2_stacks == 0
    r1, _ = step(request(1), d.cast_normal_attack(1), incoming_damage=100)
    assert state(r1).c2_stacks == 0
    r, _ = step(request(2), d.cast_normal_attack(1))
    assert state(r).c2_stacks == 0


def test_c4_skill_bonus_window():
    r = activate_c4(request(4, state=DilucState()))
    assert state(r).c4_active and not state(activate_c4(request(3, state=DilucState()))).c4_active
    _, buffed = step(r, d.cast_skill())
    _, plain = step(request(4), d.cast_skill())
    assert bonus(buffed) - bonus(plain) == pytest.approx(.4)
    _, normal = step(r, d.cast_normal_attack(1))
    _, normal_plain = step(request(4), d.cast_normal_attack(1))
    assert bonus(normal) == pytest.approx(bonus(normal_plain))
    assert not state(expire_diluc(r, 'c4')).c4_active


def test_c6_two_normal_attacks_and_combo_flag():
    r, result = step(request(6), d.cast_skill())
    assert state(r).c6_hits == 2 and state(r).skill_keeps_combo
    assert ('diluc.c6', 'refresh', 6) in [(e.key, e.operation, e.duration) for e in result.state_events]
    _, plain = step(request(6), d.cast_normal_attack(1))
    for remaining in (1, 0):
        r, hit = step(r, d.cast_normal_attack(1))
        assert bonus(hit) - bonus(plain) == pytest.approx(.3) and state(r).c6_hits == remaining
    r, hit = step(r, d.cast_normal_attack(1))
    assert bonus(hit) == pytest.approx(bonus(plain))
    r, _ = step(request(6), d.cast_skill())
    assert state(expire_diluc(r, 'c6')).c6_hits == 0
    assert not state(step(request(5), d.cast_skill())[0]).skill_keeps_combo


def test_state_roundtrip():
    st = DilucState(skill_stage=2, infusion=True, c1_enemy_above_half=True, c2_stacks=3, c2_ready=False,
                    c4_active=True, c6_hits=1, last_normal=True, skill_keeps_combo=True)
    assert DilucState.model_validate_json(st.model_dump_json()) == st


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(cons, steps, seed=None):
    r = BattleRequest(party=[PartyMember(character=load_character('diluc'), constellation=cons),
                             PartyMember(character=load_character('xingqiu'))],
                      rotations=[Rotation(steps=steps)], log_mode='full', equipment_states={'diluc': {'energy': 40}},
                      **({'seed': seed} if seed is not None else {}))
    return simulate_battle(r)


def act(action):
    return ActionCommand(action=action)


def starts(out, prefix=''):
    return [(e.frame, e.details['action']) for e in out.logs
            if e.kind == 'action_start' and e.actor == ID and e.details['action'].startswith(prefix)]


def damages(out, name=''):
    return [e for e in out.logs if e.kind == 'damage' and e.actor == ID and name in (e.details.get('skill') or '')]


def test_battle_skill_stages_cooldown_and_particles():
    out = battle(0, [act('skill'), act('skill'), act('skill'), Wait(frames=60)])
    assert out.completed, out.error
    assert [a for _, a in starts(out, 'skill')] == ['skill', 'skill_2', 'skill_3']
    frames = [f for f, _ in starts(out, 'skill')]
    assert frames[1] - frames[0] == 31 and frames[2] - frames[1] == 37
    hits = [e.frame for e in damages(out, '逆焰之刃')]
    assert [h - f for h, f in zip(hits, frames)] == [24, 28, 46]
    spawned = sum(e.details.get('count', 0) for e in out.logs if e.kind == 'particles_spawn' and e.actor == ID)
    assert 3 <= spawned <= 6
    # 第三段后回到第一段，但首段冷却仍在进行。
    again = battle(0, [act('skill'), act('skill'), act('skill'), act('skill')])
    assert not again.completed and 'cooldown' in again.error
    # 连续施放窗口 4 秒：超时后回到第一段（同样受冷却限制）。
    late = battle(0, [act('skill'), Wait(frames=241), act('skill')])
    assert not late.completed and 'cooldown' in late.error
    ok = battle(0, [act('skill'), Wait(frames=200), act('skill')])
    assert ok.completed and [a for _, a in starts(ok, 'skill')] == ['skill', 'skill_2']


def test_battle_burst_hits_snapshot_and_infusion():
    out = battle(0, [act('burst'), act('normal'), Wait(frames=700), act('normal')])
    assert out.completed, out.error
    start = starts(out, 'burst')[0][0]
    assert [e.frame - start for e in damages(out, '黎明')] == [101, 112, 124, 136, 148]
    snapshot = [e for e in out.logs if e.kind == 'stat_snapshot' and e.actor == ID]
    assert [e.frame - start for e in snapshot] == [100]
    normals = damages(out, '淬炼之剑')
    assert [e.details['element'] for e in normals] == ['pyro', 'none']
    assert any(e.kind == 'state_expire' and e.details['key'] == 'diluc.infusion' and e.frame - start == 720
               for e in out.logs)
    full = battle(0, [act('burst[dot=8,explosion=1]'), Wait(frames=220)])
    assert full.completed, full.error
    start = starts(full, 'burst')[0][0]
    assert [e.frame - start for e in damages(full, '黎明')] == [101, *range(112, 197, 12), 202]


def test_battle_c4_activates_two_seconds_after_hit():
    def second_stage_bonus(wait):
        out = battle(4, [act('skill'), Wait(frames=wait), act('skill'), Wait(frames=60)])
        assert out.completed, out.error
        return damages(out, '二段')[0].details['breakdown']['damage_bonus_multiplier']
    # 第一段在第 24 帧命中，第 144 帧起 2 秒内逆焰之刃伤害 +40%；第二段在施放后 28 帧命中。
    assert second_stage_bonus(100) - second_stage_bonus(0) == pytest.approx(.4)
    # 第 238 帧施放第二段（仍在 4 秒窗口内），第 266 帧命中时四命已于第 264 帧结束。
    assert second_stage_bonus(207) == pytest.approx(second_stage_bonus(0))


def test_battle_c6_keeps_combo_and_attack_speed():
    out = battle(6, [act('normal'), act('normal'), act('skill'), act('normal'), act('normal'), Wait(frames=60)])
    assert out.completed, out.error
    assert [a for _, a in starts(out, 'normal')] == ['normal_attack_1', 'normal_attack_2', 'normal_attack_3',
                                                      'normal_attack_4']
    c0 = battle(0, [act('normal'), act('normal'), act('skill'), act('normal'), Wait(frames=60)])
    assert [a for _, a in starts(c0, 'normal')][-1] == 'normal_attack_1'
    # 攻速只作用于逆焰之刃后的第二次普攻（gcsim 在施放时按角色状态判断，第一次普攻时仍处于战技状态）；
    # 二段 46 - int(46 * .2) = 37 帧早于命中帧，按 gcsim CanQueueAfter 抬回第 39 帧。
    speed = battle(6, [act('skill'), act('normal'), act('normal'), act('normal'), Wait(frames=60)])
    frames = [f for f, _ in starts(speed, 'normal')]
    assert frames[1] - frames[0] == 32 and frames[2] - frames[1] == 39


def test_battle_charged_attack_uses_provisional_timing():
    out = battle(0, [act('burst'), act('charged_attack'), Wait(frames=30)])
    assert out.completed, out.error
    start = starts(out, 'charged')[0][0]
    hit = damages(out, '重击终结')[0]
    assert hit.frame - start == 40 and hit.details['element'] == 'pyro'
    assert any('diluc.charged_attack: provisional timing' in a for a in out.assumptions)
