"""可莉：固定数据、普攻/重击/下落、蹦蹦炸弹、轰轰火花、突破天赋、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, HitContext, PartyMember, Rotation, Swap,
                          Wait, apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.action_log import TraceCollector
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.klee import actions as k
from gi_simulator.skills.klee.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.klee.mechanics import expire_klee
from gi_simulator.skills.klee.models import KleeState
from gi_simulator.skills.klee.validation import validate_data

ID = 10000029
FIXTURES = Path(__file__).with_name('fixtures') / 'klee'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['klee']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, state=None, extra_party=(), buffs=()):
    level = {6: 90, 4: 70, 3: 60, 0: 20}[ascension]
    r = ActionRequest(action=k.cast_skill(), party=[
        PartyMember(character=load_character('klee', level=level, ascension=ascension),
                    constellation=cons, buffs=list(buffs)),
        *extra_party,
    ])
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


# ---- 数据与定义 -------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('klee')
    assert registration.energy_max == 60 and registration.constellation_id == 2901
    assert DEFINITION.talent_upgrades == {'combat2': 3, 'combat3': 5}
    resolve(registration.validate_data)(None)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', list(DEFINITION.components))
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    component = DEFINITION.components[key]
    skill = k.damage(key, level)
    assert skill.element == Element.PYRO
    if component.fixed_multiplier is not None:
        assert skill.multiplier == pytest.approx(component.fixed_multiplier / 100)
    else:
        combat, name, _, _ = component.rule
        assert skill.multiplier == pytest.approx(param(combat, name, level) * component.ratio)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/klee.json'
    data = json.loads(path.read_text())
    data['c2']['description'] = data['c2']['description'].replace('23%', '25%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c2'):
        validate_data(tmp_path)


# ---- 普攻、重击、下落、战技与爆发 -------------------------------------------------

def test_basic_attacks_constellation_levels_and_errors():
    r = request(5)
    for n, p in ((1, 'param1'), (2, 'param2'), (3, 'param3')):
        _, res = step(r, k.cast_normal_attack(n))
        assert multipliers(res) == [pytest.approx(param('combat1', p))]
    _, ca = step(r, k.cast_charged_attack())
    assert multipliers(ca) == [pytest.approx(param('combat1', 'param4'))]
    _, pl = step(r, k.cast_high_plunge(collision=1))
    assert multipliers(pl) == [pytest.approx(param('combat1', 'param6')), pytest.approx(param('combat1', 'param8'))]

    # 3 命提升战技，5 命提升爆发
    _, sk = step(request(3), k.cast_skill(bounce=1, mine=1))
    assert multipliers(sk) == [pytest.approx(param('combat2', 'param1', 13)),
                               pytest.approx(param('combat2', 'param4', 13))]
    _, bw = step(request(5), k.cast_burst_wave(hits=3))
    assert multipliers(bw) == [pytest.approx(param('combat3', 'param1', 13))] * 3
    _, c1 = step(request(5), k.cast_c1_spark())
    assert multipliers(c1) == [pytest.approx(param('combat3', 'param1', 13) * 1.2)]

    with pytest.raises(ValueError):
        k.cast_normal_attack(4)
    with pytest.raises(ValueError, match='hold'):
        step(request(), DEFINITION.action('skill_hold'))
    with pytest.raises(ValueError, match='Constellation 1'):
        step(request(0), k.cast_c1_spark())
    with pytest.raises(ValueError, match='Constellation 4'):
        step(request(3), k.cast_c4_explosion())


def test_skill_params_release_and_chronological_order():
    # 默认 1 弹跳 + 2 诡雷
    _, res = step(request(), k.cast_skill())
    assert multipliers(res) == [pytest.approx(param('combat2', 'param1')),
                                pytest.approx(param('combat2', 'param4')),
                                pytest.approx(param('combat2', 'param4'))]
    # release=0 不造成伤害（仅触发施放事件）
    _, cancelled = step(request(), k.cast_skill(release=0))
    assert cancelled.damages == []
    # mine_delay 晚于首跳但早于第二跳时按命中时刻排序
    _, ordered = step(request(), k.cast_skill(bounce=2, mine=1, mine_delay=90))
    assert multipliers(ordered) == [pytest.approx(param('combat2', 'param1')),
                                    pytest.approx(param('combat2', 'param4')),
                                    pytest.approx(param('combat2', 'param1'))]
    with pytest.raises(ValueError, match='bounce'):
        step(request(), k.cast_skill(bounce=4))


def test_a1_spark_and_a4_crit_energy():
    # 消耗爆裂火花使重击增伤 +50%（相对无火花）
    _, base = step(request(0), k.cast_charged_attack())
    r = request(0, state=KleeState(spark=True))
    r, sparked = step(r, k.cast_charged_attack())
    assert not state(r).spark
    assert sparked.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(
        base.damages[0].breakdown.damage_bonus_multiplier + 0.5)

    # 突破 0 不消耗爆裂火花也不增伤
    r0 = request(0, ascension=0, state=KleeState(spark=True))
    r0, no_a1 = step(r0, k.cast_charged_attack())
    assert state(r0).spark
    assert no_a1.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.0)

    # 突破四：重击暴击全队恢复 2 点能量，进入冷却后不重复触发，到期后恢复
    teammate = PartyMember(character=load_character('bennett'))
    r = request(0, extra_party=[teammate])
    r, crit_res = step(r, k.cast_charged_attack(), hit_contexts=[HitContext(hit=True, critical=True)])
    assert [(e.target_id, e.amount) for e in crit_res.energy_events] == [(ID, 2), (10000032, 2)]
    assert not state(r).a4_ready
    r, gated = step(r, k.cast_charged_attack(), hit_contexts=[HitContext(hit=True, critical=True)])
    assert gated.energy_events == []
    r = expire_klee(r, 'a4_icd')
    assert state(r).a4_ready
    _, non_crit = step(r, k.cast_charged_attack(), hit_contexts=[HitContext(hit=True, critical=False)])
    assert non_crit.energy_events == []


def test_c2_def_shred_c4_explosion_and_c6_pyro_bonus():
    # 二命：诡雷命中后施加 -23% 防御力，第二枚诡雷起即可受益
    r, res = step(request(2), k.cast_skill(bounce=0, mine=2))
    assert any(e.effect_id == 'klee.c2' and e.buff.defense_shred == pytest.approx(0.23)
               for e in res.applied_effects)
    assert res.damages[1].breakdown.defense_multiplier > res.damages[0].breakdown.defense_multiplier

    # 六命：施放爆发开启状态并给全队 10% 火伤加成
    teammate = PartyMember(character=load_character('xiangling'))
    r, bres = step(request(6, extra_party=[teammate]), k.cast_burst())
    assert state(r).burst_active
    c6_effects = [e for e in bres.applied_effects if e.effect_id == 'klee.c6']
    assert len(c6_effects) == 2
    assert all(e.buff.elemental_damage_bonus[Element.PYRO] == pytest.approx(0.10) for e in c6_effects)

    # 四命退场爆炸：555% 攻击力，不属普/重/战/爆，同时清除 burst_active
    probe = Buff(name='probe', damage_bonus=50, damage_types=['burst'])
    r, c4_res = step(r.model_copy(deep=True, update={'party': [
        r.party[0].model_copy(deep=True, update={'buffs': [probe]}), r.party[1]]}), k.cast_c4_explosion())
    assert not state(r).burst_active
    assert multipliers(c4_res) == [pytest.approx(5.55)]
    # 仅吃到角色基础火伤（28.8%），不吃爆发增伤探针
    assert c4_res.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.288)

    # 状态 JSON 往返与输入不可变、日志不变性
    dumped = state(r).model_dump_json()
    assert KleeState.model_validate_json(dumped) == state(r)
    r_imm = request(6, state=KleeState(spark=True))
    snap = r_imm.model_dump()
    plain = calculate_action(r_imm)
    traced = calculate_action(r_imm, explanation=TraceCollector())
    assert r_imm.model_dump() == snap
    assert plain.damages[0].expected == pytest.approx(traced.damages[0].expected)


# ---- 按帧战斗 ---------------------------------------------------------------------

def test_battle_normal_lag_early_cancel_and_charged_windup():
    # N1 -> Jump 提前取消：第 6 帧出手 + 10 帧飞行 = 第 16 帧命中
    out_n1j = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('klee'))],
        rotations=[Rotation(steps=[ActionCommand(action='normal'), ActionCommand(action='jump'), Wait(frames=30)])],
        log_mode='full', seed=0))
    assert out_n1j.completed, out_n1j.error
    hits = [e for e in out_n1j.logs if e.kind == 'damage']
    assert [e.frame for e in hits] == [16]

    # Dash(21f) -> N1(9f 延迟：命中 25+10=35 -> 第 56 帧) -> CA(14f 省前摇：第 21+32=53 帧起手，命中 53+76-14+10=125)
    out_lag = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('klee'))],
        rotations=[Rotation(steps=[
            ActionCommand(action='dash'), ActionCommand(action='normal'), ActionCommand(action='charged_attack'),
            Wait(frames=120),
        ])], log_mode='full', seed=0))
    assert out_lag.completed, out_lag.error
    hits = [e for e in out_lag.logs if e.kind == 'damage']
    assert [e.frame for e in hits] == [56, 125]

    # N3 -> CA 不省前摇（gcsim：NormalCounter 归零后 windup=0）
    out_n3c = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('klee'))],
        rotations=[Rotation(steps=[
            ActionCommand(action='normal'), ActionCommand(action='normal'), ActionCommand(action='normal'),
            ActionCommand(action='charged_attack'), Wait(frames=120),
        ])], log_mode='full', seed=0))
    assert out_n3c.completed, out_n3c.error
    ca_start = next(e.frame for e in out_n3c.logs if e.kind == 'action_start' and e.details['action'] == 'charged_attack')
    ca_hit = next(e.frame for e in out_n3c.logs if e.kind == 'damage' and e.details.get('action') == 'charged_attack')
    assert ca_hit - ca_start == 86


def test_battle_skill_charges_eq_cancel_particles_and_shared_icd():
    # skill[release=0] 接 burst：不消耗战技充能，不产球，之后仍可连放两次完整战技；每次战技仅首跳产 4 颗火微粒
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('klee'))],
        equipment_states={'klee': {'energy': 60}},
        rotations=[Rotation(steps=[
            ActionCommand(action='skill[release=0]'), ActionCommand(action='burst'),
            ActionCommand(action='skill[bounce=3,mine=2]'), ActionCommand(action='skill[bounce=1,mine=0]'),
            Wait(frames=260),
        ])], log_mode='full', seed=0))
    assert out.completed, out.error
    parts = [e for e in out.logs if e.kind == 'particles_spawn' and e.actor == ID]
    assert len(parts) == 2 and all(e.details['count'] == 4 and e.details['element'] == 'pyro' for e in parts)
    # 爆发第 5 帧即开始（skill[release=0] -> burst 5 帧衔接）
    burst_start = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'burst')
    assert burst_start == 5


def test_battle_burst_waves_c4_exit_c6_energy_and_c1_determinism():
    # 完整站场轰轰火花 6 波次（18～30 段）与六命每 3 秒给队友回 3 点能量（共 3 次 = 9 点，可莉自身不回）
    def run(cons, swap_early=False, seed=0):
        steps = [ActionCommand(action='burst'), Wait(frames=120)]
        if swap_early:
            steps.extend([Swap(actor='bennett'), Wait(frames=650)])
        else:
            steps.append(Wait(frames=650))
        return simulate_battle(BattleRequest(
            party=[PartyMember(character=load_character('klee'), constellation=cons),
                   PartyMember(character=load_character('bennett'))],
            equipment_states={'klee': {'energy': 60}, 'bennett': {'energy': 0}},
            rotations=[Rotation(steps=steps)], log_mode='full', seed=seed))

    full6 = run(6, swap_early=False, seed=3)
    assert full6.completed, full6.error
    sparks = [e for e in full6.logs if e.kind == 'damage' and e.details.get('action') == 'burst_spark']
    assert 18 <= len(sparks) <= 30
    c6_energy = [e for e in full6.logs if e.kind == 'energy' and e.details.get('reason') == '火力全开']
    assert [(e.frame, e.actor, e.details['after'] - e.details['before']) for e in c6_energy] == [
        (326, 10000032, 3), (506, 10000032, 3), (686, 10000032, 3)]
    assert full6.final_state['equipment'][str(10000032)]['energy'] == pytest.approx(9.0)

    # 四命退场：提前切人立即触发 555% 爆炸（2U 火），并终止剩余波次
    early4 = run(4, swap_early=True, seed=3)
    assert early4.completed, early4.error
    c4_hits = [e for e in early4.logs if e.kind == 'damage' and e.details.get('action') == 'c4_explosion']
    assert len(c4_hits) == 1
    assert not any(e.frame > c4_hits[0].frame and e.details.get('action') == 'burst_spark' for e in early4.logs)

    # 一命：多次动作下至少有种子触发连环轰隆，且同种子完全确定
    def run_c1(seed):
        return simulate_battle(BattleRequest(
            party=[PartyMember(character=load_character('klee'), constellation=1)],
            rotations=[Rotation(steps=[
                ActionCommand(action='normal'), ActionCommand(action='normal'), ActionCommand(action='normal'),
                ActionCommand(action='charged_attack'), ActionCommand(action='skill'), Wait(frames=100),
            ])], log_mode='full', seed=seed))

    c1_counts = [sum(1 for e in run_c1(s).logs if e.kind == 'damage' and e.details.get('action') == 'c1_spark')
                 for s in range(10)]
    assert any(c >= 1 for c in c1_counts)
    assert run_c1(2).damage_by_character == run_c1(2).damage_by_character
