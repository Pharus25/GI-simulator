"""莫娜：固定数据、水中幻愿、虚实流动、星命定轨泡影与星异（含冻结延长）、突破天赋、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, HitContext, PartyMember, Reaction,
                          Rotation, Swap, Wait, apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.action_log import TraceCollector
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.mona import actions as m
from gi_simulator.skills.mona.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.mona.mechanics import collect_buffs, expire_mona
from gi_simulator.skills.mona.models import MonaState
from gi_simulator.skills.mona.validation import validate_data

ID = 10000041
FIXTURES = Path(__file__).with_name('fixtures') / 'mona'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['mona']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, state=None, extra_party=(), buffs=()):
    level = {6: 90, 4: 70, 3: 60, 0: 20}[ascension]
    r = ActionRequest(action=m.cast_skill(), party=[
        PartyMember(character=load_character('mona', level=level, ascension=ascension),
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
    registration = character_registration('mona')
    assert registration.energy_max == 60 and registration.constellation_id == 4101
    assert DEFINITION.talent_upgrades == {'combat3': 3, 'combat2': 5}
    resolve(registration.validate_data)(None)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', list(DEFINITION.components))
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    component = DEFINITION.components[key]
    skill = m.damage(key, level)
    assert skill.element == Element.HYDRO
    if component.fixed_multiplier is not None:
        assert skill.multiplier == pytest.approx(component.fixed_multiplier / 100)
    else:
        combat, name, _, _ = component.rule
        assert skill.multiplier == pytest.approx(param(combat, name, level) * component.ratio)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/mona.json'
    data = json.loads(path.read_text())
    data['c4']['description'] = data['c4']['description'].replace('15%', '20%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c4'):
        validate_data(tmp_path)


# ---- 基础技能、突破四与显式泡影/星异/命座 -----------------------------------------

def test_basic_attacks_skill_and_constellation_levels():
    r = request(5)
    for n, p in ((1, 'param1'), (2, 'param2'), (3, 'param3'), (4, 'param4')):
        _, res = step(r, m.cast_normal_attack(n))
        assert multipliers(res) == [pytest.approx(param('combat1', p))]
    _, ca = step(r, m.cast_charged_attack())
    assert multipliers(ca) == [pytest.approx(param('combat1', 'param5'))]
    _, sk = step(r, m.cast_skill())
    assert multipliers(sk) == [*([pytest.approx(param('combat2', 'param1', 13))] * 4),
                               pytest.approx(param('combat2', 'param2', 13))]
    _, a1 = step(r, m.cast_a1_explosion())
    assert multipliers(a1) == [pytest.approx(param('combat2', 'param2', 13) * 0.5)]
    _, boom = step(request(3), m.cast_burst_explosion())
    assert multipliers(boom) == [pytest.approx(param('combat3', 'param2', 13))]

    with pytest.raises(ValueError):
        m.cast_normal_attack(5)
    with pytest.raises(ValueError, match='Ascension 1'):
        step(request(0, ascension=0), m.cast_a1_explosion())


def test_a4_er_to_hydro_damage_bonus():
    # 90 级莫娜自带 132% 充能 -> 突破四获得 26.4% 水伤加成；再加 50% 充能 Buff -> 36.4%
    _, base = step(request(0, ascension=6), m.cast_normal_attack(1))
    _, low = step(request(0, ascension=3), m.cast_normal_attack(1))
    _, plus_er = step(request(0, ascension=6, buffs=[Buff(name='er', energy_recharge=50)]), m.cast_normal_attack(1))
    assert low.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.0)
    assert base.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.0 + 1.32 * 0.2)
    assert plus_er.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.0 + 1.82 * 0.2)


def test_burst_bubble_omen_freeze_extension_c1_c4_and_c6():
    teammate = PartyMember(character=load_character('xiangling'))
    r = request(6, extra_party=[teammate])
    # 施放爆发：施加泡影（0 伤害），此时队友已可吃到星异 +60% 增伤与四命 +15% 暴击率
    r, bres = step(r, m.cast_burst())
    assert bres.damages[0].expected == 0
    assert state(r).bubble and not state(r).omen
    team_buffs = collect_buffs(r, 1)
    assert any(b.damage_bonus == pytest.approx(0.60) for b in team_buffs)
    assert any(b.crit_rate == pytest.approx(0.15) for b in team_buffs)

    # 冻结敌人受击不打破泡影
    r_frz, _ = step(r, m.cast_normal_attack(1), hit_contexts=[HitContext(hit=True, enemy_auras=['frozen'])])
    assert state(r_frz).bubble and not state(r_frz).omen

    # 非冻结敌人受击：打破泡影 -> 开启星异、产生泡影破裂追加攻击、一命赋予 8 秒反应增伤
    r_pop, pop_res = step(r, m.cast_normal_attack(1), hit_contexts=[HitContext(hit=True)])
    assert not state(r_pop).bubble and state(r_pop).omen
    assert any(f.skill.source.key == 'burst_explosion' for f in pop_res.followups)
    c1_eff = next(e for e in pop_res.applied_effects if e.effect_id == 'mona.c1')
    assert c1_eff.target_index == 0 and c1_eff.duration == 8
    assert any(Reaction.VAPORIZE in mod.reactions and mod.damage_bonus == pytest.approx(0.15)
               for mod in c1_eff.buff.reaction_modifiers)
    assert any(Reaction.SWIRL in mod.reactions and Element.HYDRO in mod.elements
               for mod in c1_eff.buff.reaction_modifiers)

    # 到期后星异与四命消失
    r_exp = expire_mona(r_pop, 'omen')
    assert not state(r_exp).omen and collect_buffs(r_exp, 1) == []

    # 六命重击增伤与命中清零
    r_c6 = request(6, state=MonaState(c6_stacks=3))
    r_after_ca, ca_res = step(r_c6, m.cast_charged_attack())
    assert not state(r_after_ca).c6_stacks
    assert ca_res.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.0 + 1.32 * 0.2 + 1.8)

    # 状态 JSON 往返、输入不可变与日志不变性
    assert MonaState.model_validate_json(state(r_pop).model_dump_json()) == state(r_pop)
    r_imm = request(6, state=MonaState(bubble=True, c6_stacks=2))
    snap = r_imm.model_dump()
    plain = calculate_action(r_imm)
    traced = calculate_action(r_imm, explanation=TraceCollector())
    assert r_imm.model_dump() == snap
    assert plain.damages[0].expected == pytest.approx(traced.damages[0].expected)


# ---- 按帧战斗 ---------------------------------------------------------------------

def test_battle_skill_tap_hold_particles_and_charged_windup():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('mona'))],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), ActionCommand(action='charged_attack'), Wait(frames=650),
            ActionCommand(action='skill_hold'), Wait(frames=400),
        ])], log_mode='full', seed=0))
    assert out.completed, out.error
    skill_hits = [e for e in out.logs if e.kind == 'damage' and e.details.get('action') == 'skill']
    assert [e.frame for e in skill_hits] == [86, 145, 204, 263, 329]
    hold_hits = [e for e in out.logs if e.kind == 'damage' and e.details.get('action') == 'skill_hold']
    hold_start = hold_hits[0].details['cast_frame']
    assert [e.frame - hold_start for e in hold_hits] == [101, 160, 219, 278, 344]
    # 从战技衔接重击省去 14 帧前摇（66 - 14 = 52）
    ca = next(e for e in out.logs if e.kind == 'damage' and e.details.get('action') == 'charged_attack')
    assert ca.frame - ca.details['cast_frame'] == 52
    # 两次爆裂各产 3～4 颗水微粒
    parts = [e for e in out.logs if e.kind == 'particles_spawn' and e.actor == ID]
    assert len(parts) == 2 and all(e.details['count'] in (3, 4) and e.details['element'] == 'hydro' for e in parts)


def test_battle_dash_a1_phantom_and_c6_stacks():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('mona'), constellation=6)],
        rotations=[Rotation(steps=[
            ActionCommand(action='dash[f=180]'), ActionCommand(action='charged_attack'),
            ActionCommand(action='charged_attack'), Wait(frames=200),
        ])], log_mode='full', seed=0))
    assert out.completed, out.error
    # dash[f=180] -> CA 衔接帧 36+180=216：120 帧生成突破一虚影 -> 240 帧破裂；59/119/179 帧叠满 3 层六命
    a1_hits = [e for e in out.logs if e.kind == 'damage' and e.details.get('action') == 'a1_explosion']
    assert [e.frame for e in a1_hits] == [240]
    ca_hits = [e for e in out.logs if e.kind == 'damage' and e.details.get('action') == 'charged_attack']
    assert len(ca_hits) == 2
    # 首段重击享受 +180% 六命增伤，第二段重击已清零
    assert ca_hits[0].details['breakdown']['damage_bonus_multiplier'] == pytest.approx(
        ca_hits[1].details['breakdown']['damage_bonus_multiplier'] + 1.8)


def test_battle_bubble_auto_break_and_c2_followup():
    # 无人打破泡影时，泡影在 107 + 480 = 587 帧自动破裂，588 帧造成泡影破裂伤害
    out_auto = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('mona'))],
        equipment_states={'mona': {'energy': 60}},
        rotations=[Rotation(steps=[ActionCommand(action='burst'), Wait(frames=500)])],
        log_mode='full', seed=0))
    assert out_auto.completed, out_auto.error
    boom = [e for e in out_auto.logs if e.kind == 'damage' and e.details.get('action') == 'burst_explosion']
    assert [e.frame for e in boom] == [588]

    # 二命：普攻命中 20% 几率 53 帧后自动重击，同种子确定
    def run_c2(seed):
        return simulate_battle(BattleRequest(
            party=[PartyMember(character=load_character('mona'), constellation=2)],
            rotations=[Rotation(steps=[
                ActionCommand(action='normal'), ActionCommand(action='normal'),
                ActionCommand(action='normal'), ActionCommand(action='normal'), Wait(frames=80),
            ])], log_mode='full', seed=seed))

    ca_counts = [sum(1 for e in run_c2(s).logs if e.kind == 'damage' and e.details.get('action') == 'charged_attack')
                 for s in range(15)]
    assert any(c >= 1 for c in ca_counts)
    assert run_c2(3).damage_by_character == run_c2(3).damage_by_character
