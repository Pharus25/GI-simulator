"""玛薇卡：固定数据、诸火武装与夜魂加持、战意、燔天之时与死生之炉、突破与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.events import NightsoulBurstEvent, NightsoulConsumeEvent
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.mavuika import actions as mv
from gi_simulator.skills.mavuika import mechanics
from gi_simulator.skills.mavuika.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.mavuika.models import MavuikaState
from gi_simulator.skills.mavuika.validation import validate_data

ID = 10000106
FIXTURES = Path(__file__).with_name('fixtures') / 'mavuika'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['mavuika']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(spirit=200):
    r = ActionRequest(action=mv.cast_skill(), party=[
        PartyMember(character=load_character('mavuika')), PartyMember(character=load_character('xingqiu'))])
    r.character_states[ID] = MavuikaState(spirit=spirit)
    return r


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('mavuika')
    assert registration.energy_max == 0 and registration.constellation_id == 10601
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', list(DEFINITION.components))
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert mv.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/mavuika.json'
    data = json.loads(path.read_text())
    data['passive1']['description'] = data['passive1']['description'].replace('30%', '20%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive1'):
        validate_data(tmp_path)


def test_skill_forms_and_bike_attacks():
    r, _ = step(request(), mv.cast_skill())
    assert state(r).blessing and state(r).form == 'ring' and state(r).nightsoul == 80
    r, ring = step(r, mv.cast_ring())
    assert ring.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param2'))
    assert state(r).nightsoul == 77
    r, _ = step(request(), mv.cast_skill_hold())
    assert state(r).form == 'bike'
    r, hit = step(r, mv.cast_bike(1))
    assert hit.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param4'))
    assert state(r).nightsoul == 79
    r, _ = step(r, mv.cast_skill())  # 驰轮车中点按只刷新驰轮车
    assert state(r).form == 'bike'
    with pytest.raises(ValueError, match='bike_attack'):
        step(r, mv.cast_normal(1))


def test_spirit_from_consumption_and_normal_hits():
    r = request(spirit=0)
    effects = ActionEffects()
    mechanics.on_event(r, NightsoulConsumeEvent(source_id=10000025, amount=12.5), effects)
    assert state(r).spirit == 12.5
    r, _ = step(r, mv.cast_normal(1))
    assert state(r).spirit == 14 and not state(r).spirit_ready
    with pytest.raises(ValueError, match='Fighting Spirit'):
        step(r, mv.cast_burst())


def test_burst_crucible_sunfell_and_a4():
    r, burst = step(request(spirit=200), mv.cast_burst())
    s = state(r)
    assert s.crucible and s.spirit == 0 and s.burst_spirit == 200 and s.form == 'bike' and s.blessing
    atk = resolve_member_stats(r, 0)['attack']
    assert burst.damages[0].breakdown.additive_base_damage == pytest.approx(200 * param('combat3', 'param3') * atk,
                                                                          rel=1e-3)
    r, hit = step(r, mv.cast_bike(1))
    assert hit.damages[0].breakdown.additive_base_damage == pytest.approx(200 * param('combat3', 'param4') * atk,
                                                                        rel=1e-3)
    assert s.nightsoul == state(r).nightsoul  # 死生之炉期间不消耗
    a4 = [b for b in collect_character_buffs(r, 0) if b.name == '「基扬戈兹」']
    assert a4[0].damage_bonus == pytest.approx(.4)


def test_a1_on_nightsoul_burst():
    r = request()
    mechanics.on_event(r, NightsoulBurstEvent(source_id=10000025), ActionEffects())
    assert [b.attack_percent for b in collect_character_buffs(r, 0) if b.name == '炎花献礼'] == [pytest.approx(.3)]


def test_state_roundtrip():
    s = MavuikaState(blessing=True, nightsoul=55.5, form='bike', spirit=123.4, crucible=True, burst_spirit=180,
                     a4_steps=7, a1=True)
    assert MavuikaState.model_validate_json(s.model_dump_json()) == s


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(steps):
    return simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('mavuika')), PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=steps)], log_mode='full', seed=1))


def test_battle_ring_ticks_and_drain():
    out = battle([ActionCommand(action='skill'), Swap(actor='xingqiu'), Wait(frames=700)])
    assert out.completed, out.error
    rings = [e.frame for e in out.logs if e.kind == 'damage' and '焚曜之环' in e.details['skill']]
    assert rings[:2] == [120, 240]
    # 80 点：每秒消耗 5 点并每 2 秒再消耗 3 点，约 12 秒内耗尽；此时已结束 700 帧内未耗尽。
    assert out.final_state['characters'][str(ID)]['blessing']


def test_battle_burst_bike_attacks_and_a4_decay():
    out = battle([ActionCommand(action='skill_hold'), ActionCommand(action='burst'),
                  *[ActionCommand(action='normal') for _ in range(5)], Wait(frames=1300)])
    assert out.completed, out.error
    starts = [e.details['action'] for e in out.logs if e.kind == 'action_start' and e.actor == ID]
    assert starts[2:7] == [f'bike_attack_{n}' for n in range(1, 6)]
    final = out.final_state['characters'][str(ID)]
    assert final['a4_steps'] == 0 and not final['crucible']
