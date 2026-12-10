"""法尔伽：固定数据、狂飙突进与元素转化、四风将起可用次数、苍噬、突破天赋、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.varka import actions as v
from gi_simulator.skills.varka import mechanics
from gi_simulator.skills.varka.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.varka.mechanics import advance_four_winds, expire_varka
from gi_simulator.skills.varka.models import VarkaState
from gi_simulator.skills.varka.validation import validate_data

ID = 10000128
XINGQIU = 10000025
KAZUHA = 10000047
FIXTURES = Path(__file__).with_name('fixtures') / 'varka'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['varka']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, state=None, attack=None, team=('xingqiu',)):
    level = {6: 90, 4: 70, 3: 60, 1: 40, 0: 20}[ascension]
    r = ActionRequest(action=v.cast_skill(), party=[
        PartyMember(character=load_character('varka', level=level, ascension=ascension), constellation=cons),
        *(PartyMember(character=load_character(key)) for key in team)])
    if attack is not None:
        r.party[0].buffs.append(Buff(name='test ATK', flat_attack=attack - resolve_member_stats(r, 0)['attack']))
    if state is not None:
        r.character_states[ID] = state
    return r


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def effects(r, action):
    r = r.model_copy(deep=True, update={'action': action})
    mechanics.initialize_state(r)
    return mechanics.build_effects(r)


def keys(built):
    return [d.source.key for d in built.damages]


def storm(**extra):
    return VarkaState(**{'mode': True, 'charges': 0, 'recovery': 11, 'conversion': 'hydro', **extra})


# ---- 数据与定义 -------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('varka')
    assert registration.energy_max == 60
    assert DEFINITION.talent_upgrades == {'combat2': 3, 'combat3': 5}
    resolve(registration.validate_data)(None)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', [k for k, c in DEFINITION.components.items() if c.fixed_multiplier is None])
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    component = DEFINITION.components[key]
    combat, name, element, _ = component.rule
    skill = v.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    assert skill.damage_type == component.damage_type
    assert skill.element == (Element.NONE if element == 'none' else Element.ANEMO)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/varka.json'
    data = json.loads(path.read_text())
    data['passive1']['description'] = data['passive1']['description'].replace('220%', '200%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive1'):
        validate_data(tmp_path)


# ---- 元素转化与狂飙突进 -----------------------------------------------------------------------

@pytest.mark.parametrize('team,element', [(('xingqiu',), Element.HYDRO), (('shenhe', 'xingqiu'), Element.HYDRO),
                                          (('shenhe',), Element.CRYO), (('kaedeharakazuha',), None)])
def test_conversion_priority(team, element):
    assert mechanics.conversion(request(team=team)) == element


def test_skill_enters_mode_with_charges_on_cooldown():
    r, result = step(request(), v.cast_skill())
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param1'))
    assert state(r).mode and state(r).charges == 0 and state(r).recovery == 11 and state(r).conversion == 'hydro'
    r, _ = step(request(1), v.cast_skill())
    assert state(r).charges == 1 and state(r).recovery == 11 and state(r).brew


@pytest.mark.parametrize('n,expected', [(1, [('storm_1_elem', Element.HYDRO)]),
                                        (2, [('storm_2_wind', Element.ANEMO), ('storm_2_elem', Element.HYDRO)]),
                                        (4, [('storm_4_elem', Element.HYDRO), ('storm_4_wind', Element.ANEMO)])])
def test_storm_attacks_alternate_elements(n, expected):
    built = effects(request(state=storm()), v.cast_normal_attack(n))
    assert [(d.source.key, d.element) for d in built.damages] == expected
    plain = effects(request(state=VarkaState()), v.cast_normal_attack(n))
    assert {d.element for d in plain.damages} == {Element.NONE}
    physical = effects(request(team=('kaedeharakazuha',), state=storm(conversion='none')), v.cast_normal_attack(1))
    assert physical.damages[0].element == Element.NONE


def test_no_plunge_in_mode_and_no_four_winds_without_conversion():
    with pytest.raises(ValueError, match='plunge'):
        effects(request(state=storm()), v.cast_high_plunge())
    team = ('kaedeharakazuha',)
    built = effects(request(team=team, state=VarkaState(mode=True, charges=2)), v.cast_charged_attack())
    assert keys(built) == ['storm_charged_elem', 'storm_charged_wind']
    assert keys(effects(request(team=team, state=VarkaState(mode=True)), v.cast_skill())) == ['skill']
    with pytest.raises(ValueError, match='Sturm und Drang'):
        effects(request(state=VarkaState()), v.cast_four_winds())


# ---- 四风将起的可用次数 -----------------------------------------------------------------------

def test_four_winds_and_azure_devour_share_charges():
    r = request(state=storm(charges=2, recovery=0))
    r, result = step(r, v.cast_skill())
    assert [d.breakdown.skill_multiplier for d in result.damages] == [
        pytest.approx(param('combat2', 'param14')), pytest.approx(param('combat2', 'param15'))]
    assert state(r).charges == 1 and state(r).recovery == 11
    r, result = step(r, v.cast_charged_attack())
    assert len(result.damages) == 4 and state(r).charges == 0
    r, result = step(r, v.cast_charged_attack())
    assert len(result.damages) == 2
    with pytest.raises(ValueError, match='charges'):
        step(r, v.cast_skill())


def test_charges_recover_one_after_another():
    r = request(state=storm())
    later = advance_four_winds(r, 11)
    assert state(later).charges == 1 and state(later).recovery == 11
    later = advance_four_winds(r, 25)
    assert state(later).charges == 2 and state(later).recovery == 0
    later = advance_four_winds(r, 5.5)
    assert state(later).charges == 0 and state(later).recovery == pytest.approx(5.5)


def test_storm_normal_attacks_reduce_recovery_up_to_fifteen_times():
    r = request(state=storm(recovery=1))
    r, _ = step(r, v.cast_normal_attack(1))
    assert state(r).recovery == pytest.approx(.5) and state(r).reductions == 1
    r, _ = step(r, v.cast_normal_attack(2))
    # 第二段两下命中各缩短一次：第一下剩余不足，只完成当前一次；第二下缩短下一次的 11 秒。
    assert state(r).charges == 1 and state(r).recovery == pytest.approx(10.5) and state(r).reductions == 3
    r, _ = step(request(state=storm(reductions=15)), v.cast_normal_attack(1))
    assert state(r).recovery == 11
    r, _ = step(request(state=storm()), v.cast_charged_attack())
    assert state(r).reductions == 0


# ---- 突破一 ---------------------------------------------------------------------------------

def multiplier(result, index=0):
    return result.damages[index].non_critical


@pytest.mark.parametrize('team,expected', [(('xingqiu',), 1.0), (('kaedeharakazuha',), 1.4),
                                           (('xingqiu', 'yelan'), 1.4), (('kaedeharakazuha', 'xingqiu', 'yelan'), 2.2)])
def test_a1_team_multiplier(team, expected):
    assert mechanics.a1_multiplier(request(team=team)) == expected
    conversion = 'hydro' if 'xingqiu' in team else 'none'
    _, boosted = step(request(team=team, state=storm(conversion=conversion)), v.cast_normal_attack(1))
    _, base = step(request(team=team, ascension=0, state=storm(conversion=conversion)), v.cast_normal_attack(1))
    assert boosted.damages[0].breakdown.talent_multiplier == pytest.approx(expected)
    assert base.damages[0].breakdown.talent_multiplier == 1
    _, plain = step(request(team=team, state=VarkaState()), v.cast_normal_attack(1))
    assert plain.damages[0].breakdown.talent_multiplier == 1


def test_a1_damage_bonus_from_attack():
    r = request(attack=2000, state=VarkaState())
    a1 = {b.name: b for b in collect_character_buffs(r, 0)}['晓风的行军']
    assert a1.elemental_damage_bonus == {Element.ANEMO: pytest.approx(.2), Element.HYDRO: pytest.approx(.2)}
    a1 = {b.name: b for b in collect_character_buffs(request(attack=3000, state=VarkaState()), 0)}['晓风的行军']
    assert a1.elemental_damage_bonus[Element.HYDRO] == pytest.approx(.25)
    assert not collect_character_buffs(request(team=('kaedeharakazuha',), state=VarkaState()), 0)
    assert not collect_character_buffs(request(ascension=0, state=VarkaState()), 0)


# ---- 突破四与命座 ---------------------------------------------------------------------------

def swirl(source, reaction=Reaction.SWIRL, elements=('anemo', 'hydro')):
    return ReactionEvent(source_id=source, reaction=reaction, elements=list(elements))


def test_a4_oath_stacks_per_member_interval():
    r = request(team=('xingqiu', 'kaedeharakazuha'), state=VarkaState())
    out = ActionEffects()
    mechanics.on_swirl(r, swirl(KAZUHA), out)
    mechanics.on_swirl(r, swirl(KAZUHA), out)
    mechanics.on_swirl(r, swirl(ID, Reaction.STELLAR_SWIRL, ('anemo', 'cryo')), out)
    assert state(r).oath == 2 and set(state(r).oath_cooldowns) == {KAZUHA, ID}
    r = expire_varka(r, 'oath_icd', KAZUHA)
    mechanics.on_swirl(r, swirl(KAZUHA), out)
    assert state(r).oath == 3
    assert not state(expire_varka(r, 'oath')).oath
    low = request(ascension=3, state=VarkaState())
    mechanics.on_swirl(low, swirl(ID), ActionEffects())
    assert not state(low).oath


def test_a4_oath_boosts_attacks_and_four_winds():
    _, base = step(request(state=VarkaState()), v.cast_normal_attack(1))
    _, boosted = step(request(state=VarkaState(oath=4)), v.cast_normal_attack(1))
    assert (boosted.damages[0].breakdown.damage_bonus_multiplier
            == pytest.approx(base.damages[0].breakdown.damage_bonus_multiplier + .3))
    _, winds = step(request(state=storm(charges=1, oath=2)), v.cast_four_winds())
    _, winds_base = step(request(state=storm(charges=1)), v.cast_four_winds())
    assert (winds.damages[0].breakdown.damage_bonus_multiplier
            == pytest.approx(winds_base.damages[0].breakdown.damage_bonus_multiplier + .15))
    _, burst = step(request(state=VarkaState(oath=4)), v.cast_burst())
    _, burst_base = step(request(state=VarkaState()), v.cast_burst())
    assert multiplier(burst) == pytest.approx(multiplier(burst_base))


def test_c1_brew_doubles_next_special():
    r, _ = step(request(1), v.cast_skill())
    r, first = step(r, v.cast_skill())
    _, plain = step(request(state=storm(charges=1)), v.cast_skill())
    assert multiplier(first) == pytest.approx(multiplier(plain) * 2)
    assert not state(r).brew and state(r).brew_hits == 0


def test_c2_extra_attack():
    built = effects(request(2, state=storm(charges=1)), v.cast_charged_attack())
    assert keys(built)[0] == 'c2' and built.damages[0].multiplier == pytest.approx(8)
    assert keys(effects(request(1, state=storm(charges=1)), v.cast_skill())) == ['four_winds_elem', 'four_winds_wind']


def test_c4_swirl_buffs_party():
    r = request(4, team=('xingqiu', 'kaedeharakazuha'), state=VarkaState())
    out = ActionEffects()
    mechanics.on_swirl(r, swirl(ID), out)
    ids = {e.effect_id for e in out.applied_effects}
    assert ids == {'varka.c4.anemo', 'varka.c4.hydro'} and len(out.applied_effects) == 6
    out = ActionEffects()
    mechanics.on_swirl(r, swirl(KAZUHA), out)
    assert not out.applied_effects


def test_c6_free_specials_alternate():
    r, _ = step(request(6, state=storm(charges=1)), v.cast_skill())
    assert state(r).free_azure_devour and state(r).charges == 0
    r, result = step(r, v.cast_charged_attack())
    assert len(result.damages) == 5 and not state(r).free_azure_devour and not state(r).free_four_winds
    r, _ = step(request(6, state=storm(charges=1)), v.cast_charged_attack())
    assert state(r).free_four_winds
    assert not state(expire_varka(r, 'free_four_winds')).free_four_winds
    names = {b.name: b for b in collect_character_buffs(request(6, state=VarkaState(oath=3)), 0)}
    assert names['风帜的先引·六命暴击伤害'].crit_damage == pytest.approx(.6)


def test_burst_converts_first_hit_and_extends_mode():
    built = effects(request(state=storm()), v.cast_burst())
    assert [d.element for d in built.damages] == [Element.HYDRO, Element.ANEMO]
    assert built.state_events[0].amount == pytest.approx(2.3)
    built = effects(request(team=('kaedeharakazuha',), state=VarkaState()), v.cast_burst())
    assert [d.element for d in built.damages] == [Element.ANEMO, Element.ANEMO] and not built.state_events


def test_mode_expiry_and_leaving_field():
    r, _ = step(request(), v.cast_skill())
    assert not state(expire_varka(r, 'mode')).mode
    assert mechanics.leave_field(r) and not state(r).mode
    with pytest.raises(ValueError):
        expire_varka(r, 'unknown')


def test_state_roundtrip():
    st = VarkaState(mode=True, conversion='cryo', charges=1, recovery=3.5, reductions=4, brew=True, oath=2,
                    oath_cooldowns=[KAZUHA], free_four_winds=True)
    assert VarkaState.model_validate_json(st.model_dump_json()) == st


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(cons, steps, team=('xingqiu', 'kaedeharakazuha')):
    r = BattleRequest(party=[PartyMember(character=load_character('varka'), constellation=cons),
                             *(PartyMember(character=load_character(k)) for k in team)],
                      rotations=[Rotation(steps=steps)], log_mode='full')
    return simulate_battle(r)


def act(action):
    return ActionCommand(action=action)


def damages(out):
    return [e for e in out.logs if e.kind == 'damage']


def final(out):
    return out.final_state['characters'][str(ID)]


def test_battle_normal_windup_and_frames():
    out = battle(0, [act('normal'), act('normal'), Wait(frames=60)])
    assert out.completed, out.error
    assert [e.frame for e in damages(out)][:3] == [5 + 19, 5 + 23 + 18, 5 + 23 + 28]


def test_battle_charges_recover_during_mode():
    steps = [act('skill'), *[act('normal')] * 10, act('skill'), act('charged_attack'), act('charged_attack'),
             Wait(frames=30)]
    out = battle(0, steps)
    assert out.completed, out.error
    names = [e.details['skill'] for e in damages(out)]
    assert any('四风将起' in n for n in names)
    assert sum('苍噬' in n for n in names) == 0  # 唯一的一次已用于四风将起
    # 每轮五段共 9 下命中（第一段一下），两轮 18 下，按上限只计 15 次。
    assert final(out)['reductions'] == 15


def test_battle_mode_lasts_twelve_seconds_and_burst_extends():
    out = battle(0, [act('skill'), Wait(frames=12 * 60 + 10)])
    assert out.completed, out.error
    assert not final(out)['mode']
    out = battle(0, [act('skill'), act('burst'), Wait(frames=12 * 60 - 152 + 60)])
    assert out.completed, out.error
    assert final(out)['mode']
    out = battle(0, [act('skill'), Swap(actor='xingqiu'), Wait(frames=10)])
    assert out.completed, out.error
    assert not final(out)['mode']


def test_battle_c6_free_azure_devour_and_c2():
    out = battle(6, [act('skill'), act('skill'), act('charged_attack'), Wait(frames=30)])
    assert out.completed, out.error
    names = [e.details['skill'] for e in damages(out)]
    assert sum('苍噬' in n for n in names) == 4 and sum('额外攻击' in n for n in names) == 2
    assert final(out)['charges'] == 0


def test_battle_swirls_stack_oath():
    out = battle(0, [act('skill'), act('normal'), act('normal'), Wait(frames=30)])
    assert out.completed, out.error
    assert final(out)['oath'] >= 1


def test_secret_rite_doubles_cooldown_reduction():
    r, _ = step(request(team=('sucrose', 'xingqiu'), state=storm(recovery=5)), v.cast_normal_attack(1))
    assert state(r).recovery == pytest.approx(4)
    r, _ = step(request(team=('xingqiu',), state=storm(recovery=5)), v.cast_normal_attack(1))
    assert state(r).recovery == pytest.approx(4.5)


def test_recovery_float_residue_completes_instead_of_rescheduling():
    from gi_simulator.skills.varka.mechanics import advance_in_place
    r = request(state=storm(recovery=.5))
    s = state(r)
    advance_in_place(s, .5 - 1e-12)  # 帧换算的浮点残差
    assert s.charges == 1 and s.recovery == 11


def test_battle_c6_stellar_team_finishes():
    # 回归：恢复计时只剩浮点残差时曾在同一帧无限重排，触发 max_events。
    party = [PartyMember(character=load_character(k), constellation=6)
             for k in ('odette', 'sandrone', 'sucrose', 'varka')]
    steps = [act('skill'), act('burst'), Swap(actor='sandrone'), act('skill'), act('burst'),
             Swap(actor='sucrose'), act('skill'), act('burst'),
             Swap(actor='varka'), act('skill'), *[act('normal')] * 5, act('charged_attack'),
             *[act('normal')] * 5, act('burst'), *[act('normal')] * 5, Wait(frames=120)]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='none'))
    assert out.completed, out.error
