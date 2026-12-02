"""刻晴：固定数据、星斗归位两段与雷暴连斩、天街巡游、抵天雷罚附魔、玉衡之贵、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, PartyMember, Reaction,
                          ReactionEvent, Rotation, Swap, Wait, apply_action_result, calculate_action,
                          load_character, simulate_battle)
from gi_simulator.engine.action_log import TraceCollector
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.bennett import actions as bennett
from gi_simulator.skills.keqing import actions as k
from gi_simulator.skills.keqing.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.keqing.mechanics import collect_buffs, expire_keqing
from gi_simulator.skills.keqing.models import KeqingState
from gi_simulator.skills.keqing.validation import validate_data

ID = 10000042
FIXTURES = Path(__file__).with_name('fixtures') / 'keqing'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['keqing']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, state=None, extra_party=(), buffs=()):
    level = {6: 90, 4: 70, 3: 60, 0: 20}[ascension]
    r = ActionRequest(action=k.cast_skill(), party=[
        PartyMember(character=load_character('keqing', level=level, ascension=ascension),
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
    registration = character_registration('keqing')
    assert registration.energy_max == 40 and registration.constellation_id == 4201
    assert set(registration.skill_casts) == {'skill_recast'}
    assert DEFINITION.talent_upgrades == {'combat3': 3, 'combat2': 5}
    resolve(registration.validate_data)(None)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', list(DEFINITION.components))
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    component = DEFINITION.components[key]
    skill = k.damage(key, level)
    if component.fixed_multiplier is not None:
        assert skill.multiplier == pytest.approx(component.fixed_multiplier / 100)
        assert skill.element == Element.ELECTRO
    else:
        combat, name, _, _ = component.rule
        assert skill.multiplier == pytest.approx(param(combat, name, level))
        assert skill.element == (Element.NONE if combat == 'combat1' else Element.ELECTRO)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/keqing.json'
    data = json.loads(path.read_text())
    data['c4']['description'] = data['c4']['description'].replace('25%', '30%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c4'):
        validate_data(tmp_path)


# ---- 普攻、重击、下落与星斗归位 ---------------------------------------------------

def test_basic_attacks_and_constellation_levels():
    r = request(5)
    _, n4 = step(r, k.cast_normal_attack(4))
    assert multipliers(n4) == [pytest.approx(param('combat1', 'param4')), pytest.approx(param('combat1', 'param5'))]
    _, ca = step(r, k.cast_charged_attack())
    assert multipliers(ca) == [pytest.approx(param('combat1', 'param7')), pytest.approx(param('combat1', 'param8'))]
    _, pl = step(r, k.cast_high_plunge())
    assert multipliers(pl) == [pytest.approx(param('combat1', 'param12'))]
    # 3 命提升爆发，5 命提升战技
    _, burst = step(request(3), k.cast_burst())
    assert burst.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param1', 13))
    _, skill = step(request(5), k.cast_skill())
    assert skill.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param1', 13))
    with pytest.raises(ValueError):
        k.cast_normal_attack(6)


def test_skill_stiletto_recast_and_a1_infusion():
    probe = Buff(name='probe', elemental_damage_bonus={Element.ELECTRO: 50})
    r = request(0, buffs=[probe])
    r, first = step(r, k.cast_skill())
    assert multipliers(first) == [pytest.approx(param('combat2', 'param1'))]
    assert state(r).stiletto and not state(r).infusion

    r, recast = step(r, k.cast_skill())
    assert multipliers(recast) == [pytest.approx(param('combat2', 'param2'))]
    assert not state(r).stiletto and state(r).infusion

    # 附魔把普攻、重击、下落攻击转为雷元素（吃到 50% 雷伤加成）
    for action in (k.cast_normal_attack(1), k.cast_charged_attack(), k.cast_low_plunge()):
        _, res = step(r, action)
        assert all(d.breakdown.damage_bonus_multiplier == pytest.approx(1.5) for d in res.damages)

    # 到期后恢复物理
    r = expire_keqing(r, 'infusion')
    _, phys = step(r, k.cast_normal_attack(1))
    assert phys.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.0)

    # 突破 0 不获得附魔
    r0, _ = step(request(0, ascension=0), k.cast_skill())
    r0, _ = step(r0, k.cast_skill())
    assert not state(r0).infusion

    # 无雷楔时不能直接再次施放；不支持长按瞄准
    with pytest.raises(ValueError, match='Stiletto'):
        step(request(), k.cast_skill_recast())
    with pytest.raises(ValueError, match='hold'):
        step(request(), DEFINITION.action('skill_hold'))


def test_a1_electro_infusion_overridden_by_bennett_c6():
    # 班尼特六命提供火元素附魔（+15% 火伤），同时额外加 50% 雷伤与 100% 火伤探针区分元素
    probe = Buff(name='probe', elemental_damage_bonus={Element.ELECTRO: 50, Element.PYRO: 100})
    r = request(0, buffs=[probe], extra_party=[PartyMember(character=load_character('bennett'), constellation=6)])
    r = r.model_copy(deep=True, update={'action': bennett.cast_burst(), 'caster_index': 1, 'active_index': 0})
    r = apply_action_result(r, calculate_action(r))
    r = r.model_copy(deep=True, update={'action': bennett.cast_field_tick(), 'caster_index': 1, 'active_index': 0})
    r = apply_action_result(r, calculate_action(r))
    r, _ = step(r, k.cast_skill())
    r, _ = step(r, k.cast_skill())
    assert state(r).infusion
    _, hit = step(r, k.cast_normal_attack(1))
    # 班尼特六命火伤 +15% + 探针火伤 +100% = 2.15（而非雷伤 1.5）
    assert hit.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(2.15)


def test_charged_attack_detonates_stiletto_thunderclap_slash():
    probe = Buff(name='probe', elemental_damage_bonus={Element.ELECTRO: 50}, damage_types=['skill'])
    r, _ = step(request(buffs=[probe]), k.cast_skill())
    assert state(r).stiletto
    r, res = step(r, k.cast_charged_attack())
    assert not state(r).stiletto
    assert len(res.damages) == 4
    ca1, ca2 = param('combat1', 'param7'), param('combat1', 'param8')
    tc = param('combat2', 'param3')
    assert multipliers(res) == [pytest.approx(v) for v in (ca1, tc, ca2, tc)]
    # 第 1、3 段为物理重击（1.0），第 2、4 段为雷元素战技伤害（1.5）
    assert [d.breakdown.damage_bonus_multiplier for d in res.damages] == [pytest.approx(v) for v in (1.0, 1.5, 1.0, 1.5)]


# ---- 天街巡游与突破四 -------------------------------------------------------------

def test_burst_ten_hits_and_a4_buff():
    base_cr = calculate_action(request()).damages[0].effective_crit_rate
    r, res = step(request(), k.cast_burst())
    init, slash, final = param('combat3', 'param1'), param('combat3', 'param2'), param('combat3', 'param3')
    assert multipliers(res) == [pytest.approx(v) for v in (init, *(slash for _ in range(8)), final)]
    assert state(r).a4
    # 爆发自身即享受突破四 +15% 暴击率
    assert res.damages[0].effective_crit_rate == pytest.approx(base_cr + 0.15)
    a4_buffs = collect_buffs(r, 0)
    assert any(b.crit_rate == pytest.approx(0.15) and b.energy_recharge == pytest.approx(0.15) for b in a4_buffs)
    assert collect_buffs(expire_keqing(r, 'a4'), 0) == []
    # 突破 3 未解锁突破四
    r3, _ = step(request(0, ascension=3), k.cast_burst())
    assert not state(r3).a4


# ---- 命座（一 / 四 / 六命显式规则）-------------------------------------------------

def test_c1_recast_adds_two_50_percent_hits_before_slash():
    probe = Buff(name='probe', elemental_damage_bonus={Element.ELECTRO: 40}, damage_types=['skill'])
    r, _ = step(request(1, buffs=[probe]), k.cast_skill())
    r, res = step(r, k.cast_skill())
    assert multipliers(res) == [pytest.approx(0.5), pytest.approx(0.5), pytest.approx(param('combat2', 'param2'))]
    assert all(d.breakdown.damage_bonus_multiplier == pytest.approx(1.4) for d in res.damages)


def test_c4_electro_reaction_attack_bonus():
    r = request(4, extra_party=[PartyMember(character=load_character('fischl'))])
    # 队友触发雷反应不生效
    r_other, _ = step(r, k.cast_normal_attack(1), combat_events=[
        ReactionEvent(source_id=10000031, reaction=Reaction.AGGRAVATE, elements=[Element.ELECTRO, Element.DENDRO])])
    assert not state(r_other).c4
    # 非雷反应不生效
    r_non, _ = step(r, k.cast_normal_attack(1), combat_events=[
        ReactionEvent(source_id=ID, reaction=Reaction.VAPORIZE, elements=[Element.PYRO, Element.HYDRO])])
    assert not state(r_non).c4
    # 刻晴触发超激化 -> 攻击力 +25%
    r_aggr, _ = step(r, k.cast_normal_attack(1), combat_events=[
        ReactionEvent(source_id=ID, reaction=Reaction.AGGRAVATE, elements=[Element.ELECTRO, Element.DENDRO])])
    assert state(r_aggr).c4
    assert any(b.attack_percent == pytest.approx(0.25) for b in collect_buffs(r_aggr, 0))
    # 刻晴触发雷扩散同样生效
    r_swirl, _ = step(r, k.cast_normal_attack(1), combat_events=[
        ReactionEvent(source_id=ID, reaction=Reaction.SWIRL, elements=[Element.ANEMO, Element.ELECTRO])])
    assert state(r_swirl).c4
    assert not state(expire_keqing(r_aggr, 'c4')).c4


def test_c6_four_independent_electro_stacks():
    r = request(6)
    r, _ = step(r, k.cast_skill())
    assert sum(b.elemental_damage_bonus.get(Element.ELECTRO, 0) for b in collect_buffs(r, 0)) == pytest.approx(0.06)
    # 再次施放不额外叠加，仍为 1 层；但开启附魔
    r, _ = step(r, k.cast_skill())
    assert sum(b.elemental_damage_bonus.get(Element.ELECTRO, 0) for b in collect_buffs(r, 0)) == pytest.approx(0.06)
    r, _ = step(r, k.cast_normal_attack(1))
    assert sum(b.elemental_damage_bonus.get(Element.ELECTRO, 0) for b in collect_buffs(r, 0)) == pytest.approx(0.12)
    r, _ = step(r, k.cast_charged_attack())
    assert sum(b.elemental_damage_bonus.get(Element.ELECTRO, 0) for b in collect_buffs(r, 0)) == pytest.approx(0.18)
    r, _ = step(r, k.cast_burst())
    assert sum(b.elemental_damage_bonus.get(Element.ELECTRO, 0) for b in collect_buffs(r, 0)) == pytest.approx(0.24)
    # 单项独立到期
    r = expire_keqing(r, 'c6_normal')
    assert sum(b.elemental_damage_bonus.get(Element.ELECTRO, 0) for b in collect_buffs(r, 0)) == pytest.approx(0.18)
    # 状态 JSON 往返
    dumped = state(r).model_dump_json()
    assert KeqingState.model_validate_json(dumped) == state(r)


def test_input_immutability_and_trace_invariance():
    r = request(6)
    snap = r.model_dump()
    plain = calculate_action(r)
    traced = calculate_action(r, explanation=TraceCollector())
    assert r.model_dump() == snap
    assert plain.damages[0].expected == pytest.approx(traced.damages[0].expected)


# ---- 按帧战斗 ---------------------------------------------------------------------

def test_battle_skill_recast_ignores_cd_and_c1_icd():
    def run(cons):
        return simulate_battle(BattleRequest(
            party=[PartyMember(character=load_character('keqing'), constellation=cons)],
            rotations=[Rotation(steps=[
                ActionCommand(action='skill'), ActionCommand(action='skill'),
                ActionCommand(action='normal'), ActionCommand(action='charged_attack'),
                Wait(frames=60),
            ])], log_mode='full', seed=0))

    out0 = run(0)
    assert out0.completed, out0.error
    # C0：首段雷楔 + 斩击 + N1(雷) + CA 两段(雷)
    dmgs0 = [e for e in out0.logs if e.kind == 'damage']
    assert [e.details['element'] for e in dmgs0] == ['electro'] * 5
    # 斩击产 2～3 颗雷微粒
    parts0 = [e for e in out0.logs if e.kind == 'particles_spawn' and e.actor == ID]
    assert len(parts0) == 1 and parts0[0].details['count'] in (2, 3)

    # C1：再次施放多了第 3 帧与第 16 帧两段一命伤害；一命首段附着 1U，后续两段（含斩击）受共用附着冷却不附着
    out1 = run(1)
    assert out1.completed, out1.error
    recast_hits = [e for e in out1.logs if e.kind == 'damage' and e.details.get('action') == 'skill_recast']
    assert len(recast_hits) == 3
    assert [e.frame - recast_hits[0].details['cast_frame'] for e in recast_hits] == [3, 16, 16]
    recast_auras = [e for e in out1.logs if e.kind == 'aura'
                    and e.frame in (recast_hits[0].frame, recast_hits[1].frame)]
    assert len(recast_auras) == 1 and recast_auras[0].frame == recast_hits[0].frame


def test_battle_thunderclap_slash_and_particles():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('keqing'))],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), ActionCommand(action='charged_attack'), Wait(frames=60),
        ])], log_mode='full', seed=1))
    assert out.completed, out.error
    ca_hits = [e for e in out.logs if e.kind == 'damage' and e.details.get('action') == 'charged_attack']
    assert len(ca_hits) == 4
    assert [e.frame - ca_hits[0].details['cast_frame'] for e in ca_hits] == [21, 21, 24, 24]
    assert [e.details['element'] for e in ca_hits] == ['none', 'electro', 'none', 'electro']
    assert any(e.kind == 'particles_spawn' and e.actor == ID and e.details['count'] in (2, 3) for e in out.logs)


def test_battle_burst_persists_after_swap_and_applies_four_times():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('keqing')), PartyMember(character=load_character('fischl'))],
        equipment_states={'keqing': {'energy': 40}},
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'), Swap(actor='fischl'), Wait(frames=120),
        ])], log_mode='full', seed=0))
    assert out.completed, out.error
    burst_hits = [e for e in out.logs if e.kind == 'damage' and e.actor == ID]
    assert len(burst_hits) == 10
    assert [e.frame for e in burst_hits] == [56, 82, 93, 104, 115, 126, 137, 148, 159, 197]
    auras = [e for e in out.logs if e.kind == 'aura' and e.actor == ID]
    assert [e.frame for e in auras] == [56, 104, 137, 197]


def test_battle_c2_particle_generation_and_determinism():
    def run(cons, seed=7):
        return simulate_battle(BattleRequest(
            party=[PartyMember(character=load_character('keqing'), constellation=cons)],
            rotations=[Rotation(steps=[
                ActionCommand(action='skill'), ActionCommand(action='skill'),
                ActionCommand(action='normal'), ActionCommand(action='charged_attack'),
                ActionCommand(action='normal'), ActionCommand(action='charged_attack'),
                ActionCommand(action='normal'), ActionCommand(action='charged_attack'),
                Wait(frames=60),
            ])], log_mode='full', seed=seed))

    # 多种子下二命至少能产 1 颗单粒微粒，且同种子完全一致
    c2_procs = [sum(1 for e in run(2, seed=s).logs if e.kind == 'particles_spawn' and e.details['count'] == 1)
                for s in range(10)]
    assert any(p >= 1 for p in c2_procs)
    assert run(2, seed=7).damage_by_character == run(2, seed=7).damage_by_character
    # C0 不会产生 1 颗微粒
    assert all(e.details['count'] in (2, 3) for e in run(0, seed=7).logs if e.kind == 'particles_spawn')
