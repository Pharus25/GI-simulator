"""雷电将军：固定数据、恶曜之眼、愿力、梦想一刀与梦想一心、突破、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.raidenshogun import actions as ra
from gi_simulator.skills.raidenshogun import mechanics
from gi_simulator.skills.raidenshogun.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.raidenshogun.mechanics import expire_raiden
from gi_simulator.skills.raidenshogun.models import RaidenShogunState
from gi_simulator.skills.raidenshogun.validation import validate_data
from gi_simulator.skills.xingqiu import actions as xq

ID = 10000052
XINGQIU = 10000025
FIXTURES = Path(__file__).with_name('fixtures') / 'raidenshogun'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['raidenshogun']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, er=None):
    level = {6: 90, 1: 40, 0: 20}[ascension]
    r = ActionRequest(action=ra.cast_skill(), party=[
        PartyMember(character=load_character('raidenshogun', level=level, ascension=ascension), constellation=cons),
        PartyMember(character=load_character('xingqiu'))])
    if er is not None:
        r.party[0].buffs.append(Buff(name='test ER', energy_recharge=(er - resolve_member_stats(r, 0)['energy_recharge']) * 100))
    return r


def step(r, action, *, caster=0, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': caster, 'active_index': caster, 'hit': True,
                                        **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def with_resolve(r, value):
    r = r.model_copy(deep=True)
    r.character_states.setdefault(ID, RaidenShogunState()).resolve = value
    return r


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('raidenshogun')
    assert registration.energy_max == 90 and registration.constellation_id == 5201
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', list(DEFINITION.components))
def test_components_from_pinned_fixture(key):
    component = DEFINITION.components[key]
    combat, name, element, _ = component.rule
    assert ra.damage(key, level=10).multiplier == pytest.approx(param(combat, name))
    assert ra.damage(key).element == (Element.NONE if element == 'none' else Element.ELECTRO)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/raidenshogun.json'
    data = json.loads(path.read_text())
    data['c2']['description'] = data['c2']['description'].replace('60%', '50%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c2'):
        validate_data(tmp_path)


def test_eye_burst_bonus_by_energy_and_coordinated_attack():
    r, result = step(request(), ra.cast_skill())
    assert state(r).eye_active
    eye, = [e for e in result.state_events if e.key == 'raidenshogun.eye']
    assert eye.duration == pytest.approx(param('combat2', 'param3') + 66 / 60)  # 第 66 帧起持续 25 秒
    names = {i: {b.name: b for b in collect_character_buffs(r, i)} for i in (0, 1)}
    assert names[0]['雷罚恶曜之眼'].damage_bonus == pytest.approx(param('combat2', 'param4') * 90)
    assert names[1]['雷罚恶曜之眼'].damage_bonus == pytest.approx(param('combat2', 'param4') * 80)
    assert not result.followups  # 战技自身不触发协同攻击
    r, hit = step(r, xq.cast_skill(), caster=1)
    strike = [f for f in hit.followups if f.source_id == ID]
    assert [f.skill.source.key for f in strike] == ['eye_strike']
    _, again = step(r, xq.cast_skill(), caster=1)
    assert not [f for f in again.followups if f.source_id == ID]
    assert state(expire_raiden(r, 'eye_icd')).eye_ready


def test_resolve_from_party_burst_and_c1():
    r, _ = step(request(), xq.cast_burst(), caster=1)
    assert state(r).resolve == pytest.approx(param('combat3', 'param4') * 80)
    c1, _ = step(request(1), xq.cast_burst(), caster=1)
    assert state(c1).resolve == pytest.approx(param('combat3', 'param4') * 80 * 1.2)


def test_burst_consumes_resolve_and_isshin_attacks():
    r, burst = step(with_resolve(request(), 60), ra.cast_burst())
    atk = resolve_member_stats(r, 0)['attack']
    assert state(r).isshin and state(r).consumed == 60 and state(r).resolve == 0
    assert burst.damages[0].breakdown.additive_base_damage == pytest.approx(param('combat3', 'param2') * 60 * atk)
    r, hit = step(r, ra.cast_normal(1, isshin=True))
    assert hit.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param5'))
    assert hit.damages[0].breakdown.additive_base_damage == pytest.approx(param('combat3', 'param3') * 60 * atk)
    energies = [e for e in hit.energy_events if e.reason == '梦想一心']
    assert len(energies) == 2 and state(r).restores == 1
    with pytest.raises(ValueError, match='isshin_'):
        step(r, ra.cast_normal(1))
    with pytest.raises(ValueError, match='Musou Isshin'):
        step(request(), ra.cast_normal(1, isshin=True))


@pytest.mark.parametrize('er,electro', [(1.0, 0), (2.0, .4), (2.5, .6)])
def test_a4_electro_bonus_from_excess_energy_recharge(er, electro):
    r = request(er=er)
    names = {b.name: b for b in collect_character_buffs(r, 0)}
    assert '殊胜之御体' in names
    from gi_simulator.engine.member_stats import resolve_member_snapshot
    totals = resolve_member_snapshot(r, 0).totals['elemental_damage_bonus'].get(Element.ELECTRO, 0)
    assert totals == pytest.approx(electro)
    assert '殊胜之御体' not in {b.name for b in collect_character_buffs(request(ascension=1, er=er), 0)}


def test_a4_isshin_energy_scaling():
    r, _ = step(request(er=2.0), ra.cast_burst())
    _, hit = step(r, ra.cast_normal(1, isshin=True))
    energy = [e.amount for e in hit.energy_events if e.reason == '梦想一心'][0]
    assert energy == pytest.approx(param('combat3', 'param17') * (1 + 100 * .006))


def test_c2_defense_ignore_and_c4_end():
    r, _ = step(request(4), ra.cast_burst())
    assert '斩铁断金' in {b.name for b in collect_character_buffs(r, 0)}
    effects = mechanics.end_isshin(r)
    assert [e.target_index for e in effects.applied_effects] == [1]
    assert effects.applied_effects[0].buff.attack_percent == pytest.approx(.3)


def test_state_roundtrip():
    s = RaidenShogunState(eye_active=True, resolve=33.5, isshin=True, consumed=20, restores=2)
    assert RaidenShogunState.model_validate_json(s.model_dump_json()) == s


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(cons, steps, party=('raidenshogun', 'xingqiu'), seed=1):
    r = BattleRequest(party=[PartyMember(character=load_character(k), constellation=cons) for k in party],
                      rotations=[Rotation(steps=steps)], log_mode='full', seed=seed)
    return simulate_battle(r)


def act(action):
    return ActionCommand(action=action)


def starts(out):
    return [e.details['action'] for e in out.logs if e.kind == 'action_start' and e.actor == ID
            and not e.details['background']]


def test_battle_isshin_resolution_and_swap_end():
    out = battle(4, [act('burst'), act('normal'), act('charged_attack'), Swap(actor='xingqiu'), Wait(frames=30)])
    assert out.completed, out.error
    assert starts(out) == ['burst', 'isshin_normal_attack_1', 'isshin_charged_attack']
    assert not out.final_state['characters'][str(ID)]['isshin']
    assert [e for e in out.logs if e.kind == 'buff' and e.details.get('effect') == 'raidenshogun.c4']


def test_battle_eye_strike_delay_and_interval():
    out = battle(0, [act('skill'), Swap(actor='xingqiu'), act('normal'), act('normal'), act('normal'), Wait(frames=60)])
    assert out.completed, out.error
    strikes = [e.frame for e in out.logs if e.kind == 'damage' and '协同攻击' in e.details['skill']]
    assert strikes and all(b - a >= 54 for a, b in zip(strikes, strikes[1:]))


def test_battle_a1_resolve_from_particles():
    out = battle(0, [act('skill'), Swap(actor='xingqiu'), act('skill'), Wait(frames=300)])
    assert out.completed, out.error
    assert out.final_state['characters'][str(ID)]['resolve'] >= 2


def test_battle_eye_starts_at_frame_66():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('raidenshogun')), PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Swap(actor='xingqiu'), ActionCommand(action='skill'),
                                   Wait(frames=60)])], log_mode='full'))
    assert out.completed, out.error
    # 恶曜之眼自施放后第 66 帧起生效，此前队友的命中不触发协同攻击。
    strikes = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'eye_strike']
    assert strikes and min(strikes) >= 66
