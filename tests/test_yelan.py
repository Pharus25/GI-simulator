"""夜兰：固定数据、破局、玄掷玲珑、突破天赋、命座及按帧战斗的验收用例。"""
import json
import shutil
from collections import Counter
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.yelan import actions as y
from gi_simulator.skills.yelan.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.yelan.mechanics import advance_a4, expire_yelan
from gi_simulator.skills.yelan.models import YelanState
from gi_simulator.skills.yelan.validation import validate_data

ID = 10000060
SKIRK = 10000114
FIXTURES = Path(__file__).with_name('fixtures') / 'yelan'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['yelan']
HP = 40000


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, level=None, partners=('kaeya',), state=None):
    level = level or {6: 90, 4: 70, 3: 60, 0: 20}[ascension]
    r = ActionRequest(action=y.cast_skill(), party=[
        PartyMember(character=load_character('yelan', level=level, ascension=ascension), constellation=cons),
        *[PartyMember(character=load_character(p)) for p in partners]])
    if state is not None:
        r.character_states[ID] = state
    return r


def pin_hp(r):
    """固定夜兰施放前的生命值上限（含突破一），伤害可用独立算式核对。"""
    r = r.model_copy(deep=True)
    from gi_simulator.skills.runtime import initialize_party
    probe = r.model_copy(deep=True)
    initialize_party(probe)
    r.party[0].buffs.append(Buff(name='test HP', flat_hp=HP - resolve_member_stats(probe, 0)['hp']))
    return r


def step(r, action, *, caster=0, active=None, **kwargs):
    update = {'action': action, 'caster_index': caster,
              'active_index': caster if active is None else active, 'hit': True}
    r = r.model_copy(deep=True, update={**update, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def buff_names(r, index):
    return {b.name: b for b in collect_character_buffs(r, index)}


# ---- 数据与定义 -------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('yelan')
    assert registration.energy_max == 70 and registration.constellation_id == 6001
    assert DEFINITION.talent_upgrades == {'combat3': 3, 'combat2': 5}
    resolve(registration.validate_data)(None)


@pytest.mark.parametrize('key', [k for k, v in DEFINITION.components.items() if v.fixed_multiplier is None])
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    component = DEFINITION.components[key]
    combat, name, element, scaling = component.rule
    skill = y.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    assert skill.scaling_stat.value == scaling and skill.damage_type == component.damage_type
    assert skill.element == (Element.NONE if element == 'none' else Element.HYDRO)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/yelan.json'
    data = json.loads(path.read_text())
    data['c6']['description'] = data['c6']['description'].replace('156%', '160%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c6'):
        validate_data(tmp_path)


def test_mechanism_ids_unique_and_resolvable():
    ids = [m['id'] for m in MECHANISMS]
    assert len(ids) == len(set(ids))
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


# ---- 普攻、破局 -------------------------------------------------------------------

def test_fourth_normal_has_two_equal_arrows():
    _, result = step(request(), y.cast_normal_attack(4))
    assert [d.breakdown.skill_multiplier for d in result.damages] == [pytest.approx(param('combat1', 'param4'))] * 2


def test_breakthrough_barb_consumes_state_and_scales_with_hp():
    r = pin_hp(request())
    r, result = step(r, y.cast_breakthrough_barb())
    breakdown = result.damages[0].breakdown
    assert breakdown.scaling_stat_value == pytest.approx(HP)
    assert breakdown.skill_multiplier == pytest.approx(param('combat1', 'param7'))
    assert not r.character_states[ID].breakthrough
    with pytest.raises(ValueError, match='Breakthrough'):
        step(r, y.cast_breakthrough_barb())


# ---- 突破一 ------------------------------------------------------------------------

@pytest.mark.parametrize('partners,percent', [
    ((), 6), (('xingqiu',), 6), (('kaeya',), 12), (('kaeya', 'bennett'), 18),
    (('kaeya', 'bennett', 'fischl'), 30)])
def test_a1_hp_by_element_count(partners, percent):
    r, _ = step(request(partners=partners), y.cast_normal_attack(1))
    assert buff_names(r, 0)['猜先有方'].hp_percent == pytest.approx(percent / 100)
    if partners:
        assert '猜先有方' not in buff_names(r, 1)
    low, _ = step(request(ascension=0, partners=partners), y.cast_normal_attack(1))
    assert '猜先有方' not in buff_names(low, 0)


# ---- 战技与四命 ---------------------------------------------------------------------

@pytest.mark.parametrize('cons,level', [(0, 10), (5, 13)])
def test_skill_damage_scales_with_hp(cons, level):
    _, result = step(pin_hp(request(cons)), y.cast_skill())
    breakdown = result.damages[0].breakdown
    assert breakdown.scaling_stat_value == pytest.approx(HP)
    assert breakdown.skill_multiplier == pytest.approx(param('combat2', 'param1', level))


def test_c4_marks_stack_to_cap_and_expire():
    r = request(4)
    for marks in (1, 2, 3, 4, 4):
        r, result = step(r, y.cast_skill())
        assert r.character_states[ID].c4_marks == marks
        assert ('yelan.c4', 25) in {(e.key, e.duration) for e in result.state_events}
    assert buff_names(r, 1)['诓惑者，接树移花'].hp_percent == pytest.approx(.4)
    r, _ = step(r, y.cast_skill(), hit=False)
    assert r.character_states[ID].c4_marks == 4
    assert not expire_yelan(r, 'c4').character_states[ID].c4_marks
    r3, _ = step(request(3), y.cast_skill())
    assert r3.character_states[ID].c4_marks == 0


# ---- 元素爆发与突破四 ---------------------------------------------------------------

def test_burst_starts_throw_and_a4_ramps_for_active_member():
    r, result = step(pin_hp(request()), y.cast_burst())
    state = r.character_states[ID]
    assert state.burst_active and state.a4_seconds == 0
    assert {(e.key, e.duration) for e in result.state_events} == {('yelan.burst', 15)}
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param1'))
    r.active_index = 1
    assert '妙转随心' not in buff_names(r, 0)
    for seconds, bonus in ((0, 1), (1, 4.5), (10, 36), (14, 50)):
        assert buff_names(advance_a4(r, seconds), 1)['妙转随心'].damage_bonus == pytest.approx(bonus / 100)
    assert advance_a4(advance_a4(r, 14), 5).character_states[ID].a4_seconds == 14
    # 重新施放移除原有效果并重新计时。
    r, _ = step(advance_a4(r, 6), y.cast_burst())
    assert r.character_states[ID].a4_seconds == 0
    expired = expire_yelan(r, 'burst')
    assert not expired.character_states[ID].burst_active and '妙转随心' not in buff_names(expired, 1)


def test_a4_requires_ascension():
    r, _ = step(request(ascension=3, level=60), y.cast_burst())
    assert '妙转随心' not in buff_names(r, 0)


def test_exquisite_throw_and_c2_arrow():
    with pytest.raises(ValueError, match='Depth-Clarion'):
        step(request(), y.cast_exquisite_throw())
    r, _ = step(pin_hp(request(2)), y.cast_burst())
    r, first = step(r, y.cast_exquisite_throw())
    multipliers = [d.breakdown.skill_multiplier for d in first.damages]
    assert multipliers == [pytest.approx(.14), *[pytest.approx(param('combat3', 'param2'))] * 3]
    assert all(d.breakdown.scaling_stat_value == pytest.approx(HP) for d in first.damages)
    assert ('yelan.c2_icd', 1.8) in {(e.key, e.duration) for e in first.state_events}
    r, second = step(r, y.cast_exquisite_throw())
    assert len(second.damages) == 3
    r, third = step(expire_yelan(r, 'c2_icd'), y.cast_exquisite_throw())
    assert len(third.damages) == 4
    r0, _ = step(request(), y.cast_burst())
    _, plain = step(r0, y.cast_exquisite_throw())
    assert len(plain.damages) == 3


def test_throw_uses_burst_level_from_cast():
    r, _ = step(request(3), y.cast_burst())
    _, throw = step(r, y.cast_exquisite_throw())
    assert throw.damages[-1].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param2', 13))


# ---- 六命 -------------------------------------------------------------------------------

def test_c6_mastermind_arrows():
    r, result = step(pin_hp(request(6)), y.cast_burst())
    assert r.character_states[ID].mastermind_arrows == 5
    assert ('yelan.mastermind', 20) in {(e.key, e.duration) for e in result.state_events}
    r, n1 = step(r, y.cast_mastermind_normal_attack(1))
    _, barb = step(r, y.cast_breakthrough_barb())
    assert n1.damages[0].expected == pytest.approx(barb.damages[0].expected * 1.56)
    assert n1.damages[0].breakdown.talent_multiplier == pytest.approx(1.56)
    r, n4 = step(r, y.cast_mastermind_normal_attack(4))
    assert len(n4.damages) == 2 and r.character_states[ID].mastermind_arrows == 2
    r, _ = step(r, y.cast_mastermind_normal_attack(4))
    assert r.character_states[ID].mastermind_arrows == 0
    with pytest.raises(ValueError, match='Mastermind'):
        step(r, y.cast_mastermind_normal_attack(1))
    with pytest.raises(ValueError, match='Mastermind'):
        step(request(5), y.cast_mastermind_normal_attack(1))


def test_state_validation_and_roundtrip():
    with pytest.raises(ValueError, match='constellation 4'):
        calculate_action(request(3, state=YelanState(c4_marks=1)))
    with pytest.raises(ValueError):
        YelanState(mastermind_arrows=6)
    state = YelanState(burst_active=True, a4_seconds=7, c4_marks=2)
    assert YelanState.model_validate_json(state.model_dump_json()) == state


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(cons, steps, seed=0):
    r = BattleRequest(party=[PartyMember(character=load_character('yelan'), constellation=cons),
                             PartyMember(character=load_character('skirk'))],
                      rotations=[Rotation(steps=steps)], log_mode='full', seed=seed)
    return simulate_battle(r)


def act(action):
    return ActionCommand(action=action)


def damage_frames(out, name):
    return [e.frame for e in out.logs if e.kind == 'damage' and e.details['skill'] == name]


def starts(out, action):
    return [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == action
            and not e.details['background']]


from coordinated_helpers import expected_triggers, foreground_spans, start_delay

THROW = '渊图玲珑骰 · 玄掷玲珑伤害'


def test_battle_throw_triggers_on_normal_start_with_gate():
    out = battle(0, [act('burst'), act('normal'), act('normal'), act('normal'), Wait(frames=60), act('normal'), Wait(frames=60)])
    assert out.completed, out.error
    normals = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'].startswith('normal_attack')]
    throws = damage_frames(out, THROW)
    delay = start_delay('yelan', 'yelan')  # gcsim：夜兰自己的普攻起手延迟 6 帧
    triggers = expected_triggers(foreground_spans(out), active_from=normals[0], delay=delay)
    # 普攻开始触发并限频 60 帧；持续普攻期间每 60 帧再触发，普攻动画结束（等待）后停止。
    assert delay == 6 and triggers[0] == normals[0] + delay and normals[3] + delay in triggers
    assert any(f - delay not in normals for f in triggers)
    assert throws == [f + d for f in triggers for d in (20, 26, 32)]


def test_battle_c2_arrow_gate_and_skill_trigger():
    out = battle(2, [act('burst'), act('normal'), Wait(frames=60), act('normal'), Wait(frames=60), act('skill'),
                     Wait(frames=60)])
    assert out.completed, out.error
    arrows = damage_frames(out, '玄掷玲珑·额外水箭')
    normals = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'].startswith('normal_attack')]
    assert arrows[0] == normals[0] + start_delay('yelan', 'yelan') + 17
    # 第二次协同攻击距第一次不足 1.8 秒，不发射额外水箭。
    assert normals[1] + start_delay('yelan', 'yelan') + 17 not in arrows
    skill_hit = damage_frames(out, '萦络纵命索 · 技能伤害')[0]
    assert skill_hit + 20 in damage_frames(out, THROW)


def test_battle_breakthrough_charged_and_c1_charges():
    out = battle(1, [act('charged_attack'), act('charged_attack'), act('skill'), act('skill')])
    assert out.completed, out.error
    assert starts(out, 'charged_breakthrough_barb') and starts(out, 'charged_attack')
    no_c1 = battle(0, [act('skill'), act('skill')])
    assert not no_c1.completed and 'cooldown' in no_c1.error


def test_battle_breakthrough_chance_uses_seed():
    results = {battle(0, [act('charged_attack'), act('skill'), Wait(frames=10)], seed=s)
               .final_state['characters'][str(ID)]['breakthrough'] for s in range(12)}
    assert results == {True, False}


def test_battle_a4_and_burst_expiry_and_c6():
    out = battle(6, [act('burst'), *[act('normal') for _ in range(5)], Wait(frames=1200)])
    assert out.completed, out.error
    start = starts(out, 'burst')[0]
    expiry = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'yelan.burst']
    assert expiry == [start + 76 + 900]
    mastermind = [e.details['action'] for e in out.logs if e.kind == 'action_start'
                  and 'normal_attack' in e.details['action']]
    # 1+1+1+2 支箭后运筹帷幄耗尽，第五次普攻恢复普通箭矢。
    assert mastermind[:4] == [f'mastermind_normal_attack_{n}' for n in range(1, 5)]
    assert mastermind[4] == 'normal_attack_1'
    a4 = [e.details['after']['a4_seconds'] for e in out.logs if e.kind == 'state_change' and e.actor == ID
          and e.details['after'] and e.details['before']
          and e.details['after']['a4_seconds'] != e.details['before']['a4_seconds']]
    assert max(a4) == 14
    assert Counter(e.details['key'] for e in out.logs if e.kind == 'state_expire')['yelan.mastermind'] == 1


def test_battle_skill_hold_delays_detonation():
    # 长按（skill[hold=N]，至多 3 秒）：引爆、产球、冷却开始与衔接帧推迟 N 帧；gcsim 未实现，帧数据为暂定。
    def run(action):
        out = battle(0, [ActionCommand(action=action), Wait(frames=400)])
        assert out.completed, out.error
        hit = [e.frame for e in out.logs if e.kind == 'damage' and e.details.get('action') == 'skill']
        cd = next(e for e in out.logs if e.kind == 'cooldown' and e.details['action'] == 'skill')
        return hit, cd.details['ready_frame'], out.assumptions
    hit, ready, assumptions = run('skill')
    assert hit == [36] and ready == 33 + 600
    hit, ready, assumptions = run('skill[hold=90]')
    assert hit == [36 + 90] and ready == 33 + 90 + 600
    assert any('yelan.skill: provisional timing' in a for a in assumptions)
    hit, ready, _ = run('skill[hold=999]')
    assert hit == [36 + 180]
