"""胡桃：固定数据、彼岸蝶舞（扣血、攻击力、火元素转化）、血梅香、安神秘法、突破与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.health import HealthState
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.hutao import actions as ht
from gi_simulator.skills.hutao import mechanics
from gi_simulator.skills.hutao.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.hutao.mechanics import expire_hutao
from gi_simulator.skills.hutao.models import HutaoState
from gi_simulator.skills.hutao.validation import validate_data

ID = 10000046
XINGQIU = 10000025
FIXTURES = Path(__file__).with_name('fixtures') / 'hutao'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['hutao']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ratio=None, ascension=6):
    level = {6: 90, 1: 40, 0: 20}[ascension]
    r = ActionRequest(action=ht.cast_skill(), party=[
        PartyMember(character=load_character('hutao', level=level, ascension=ascension), constellation=cons),
        PartyMember(character=load_character('xingqiu'))])
    if ratio is not None:
        for i, m in enumerate(r.party):
            hp = resolve_member_stats(r, i)['hp']
            r.health_states[m.character.id] = HealthState(current=hp * (ratio if i == 0 else 1), maximum=hp)
    return r


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('hutao')
    assert registration.energy_max == 60 and registration.constellation_id == 4601
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', list(DEFINITION.components))
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert ht.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/hutao.json'
    data = json.loads(path.read_text())
    data['passive2']['description'] = data['passive2']['description'].replace('33%', '30%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive2'):
        validate_data(tmp_path)


def test_paramita_drain_attack_and_infusion():
    r = request(ratio=1)
    hp = resolve_member_stats(r, 0)['hp']
    r, _ = step(r, ht.cast_skill())
    assert r.health_states[ID].current == pytest.approx(hp * .7)
    assert state(r).paramita_attack == pytest.approx(min(param('combat2', 'param2') * hp,
                                                         4 * mechanics.base_attack(r.party[0])))
    assert {b.name for b in collect_character_buffs(r, 0)} >= {'彼岸蝶舞'}
    r2, _ = step(r, ht.cast_charged())
    assert state(r2).blossom
    built = mechanics.build_effects(r.model_copy(deep=True, update={'action': ht.cast_charged(), 'caster_index': 0}))
    assert built.damages[0].element == Element.PYRO
    plain = request()
    plain.character_states[ID] = HutaoState()
    plain = plain.model_copy(update={'action': ht.cast_charged(), 'caster_index': 0})
    assert mechanics.build_effects(plain).damages[0].element == Element.NONE


def test_attack_bonus_cap():
    r = request()
    r.party[0].buffs.append(Buff(name='huge HP', flat_hp=200000))
    r, _ = step(r, ht.cast_skill())
    assert state(r).paramita_attack == pytest.approx(4 * mechanics.base_attack(r.party[0]))


def test_paramita_end_a1_crit_for_others():
    r, _ = step(request(), ht.cast_skill())
    r, effects = expire_hutao(r, 'paramita')
    assert not state(r).paramita
    assert [e.target_index for e in effects.applied_effects] == [1]
    assert effects.applied_effects[0].buff.crit_rate == pytest.approx(.12)


@pytest.mark.parametrize('ratio,low', [(1, False), (.4, True)])
def test_burst_low_hp_and_a4(ratio, low):
    r, result = step(request(ratio=ratio), ht.cast_burst())
    key = 'param2' if low else 'param1'
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', key))
    assert result.healings and result.healings[0].target_id == ID
    fresh = request(ratio=ratio)
    fresh.character_states[ID] = HutaoState()
    names = {b.name for b in collect_character_buffs(fresh, 0)}
    assert ('血之灶火' in names) == low


def test_blossom_tick_and_c2():
    r, _ = step(request(2), ht.cast_burst())
    assert state(r).blossom
    _, tick = step(r, ht.cast_blossom())
    hp = resolve_member_stats(r, 0)['hp']
    assert tick.damages[0].breakdown.additive_base_damage == pytest.approx(hp * .1)
    assert not state(expire_hutao(r, 'blossom')[0]).blossom
    with pytest.raises(ValueError, match='Blood Blossom'):
        step(request(), ht.cast_blossom())


def test_state_roundtrip():
    s = HutaoState(paramita=True, paramita_attack=1234.5, skill_level=13, blossom=True, blossom_ticking=True)
    assert HutaoState.model_validate_json(s.model_dump_json()) == s


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(steps, cons=0):
    return simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('hutao'), constellation=cons),
               PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=steps)], log_mode='full', seed=1))


def test_battle_blossom_ticks_and_swap_ends_paramita():
    steps = [ActionCommand(action='skill'), ActionCommand(action='normal'), ActionCommand(action='charged_attack'),
             Wait(frames=500), Swap(actor='xingqiu'), Wait(frames=30)]
    out = battle(steps)
    assert out.completed, out.error
    charged = next(e.frame for e in out.logs if e.kind == 'damage' and e.actor == ID and '重击' in e.details['skill'])
    blossoms = [e.frame for e in out.logs if e.kind == 'damage' and e.details['skill'].startswith('蝶引来生')]
    assert blossoms == [charged + 240, charged + 480]
    assert not out.final_state['characters'][str(ID)]['paramita']
    assert [e for e in out.logs if e.kind == 'buff' and e.details.get('effect') == 'hutao.a1']
    assert [e for e in out.logs if e.kind == 'particles_spawn' and e.actor == ID]


def test_battle_paramita_charged_frames():
    out = battle([ActionCommand(action='skill'), ActionCommand(action='charged_attack'), Wait(frames=60)])
    assert out.completed, out.error
    start = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'charged_attack'][0]
    hit = next(e.frame for e in out.logs if e.kind == 'damage' and '重击' in e.details['skill'])
    assert hit - start == 3
