"""甘雨：固定数据、霜华矢与唯此一心、冰莲、冰灵珠与天地交泰、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.ganyu import actions as ga
from gi_simulator.skills.ganyu.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.ganyu.mechanics import expire_ganyu
from gi_simulator.skills.ganyu.models import GanyuState
from gi_simulator.skills.ganyu.validation import validate_data

ID = 10000037
FIXTURES = Path(__file__).with_name('fixtures') / 'ganyu'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['ganyu']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6):
    level = {6: 90, 1: 40, 0: 20}[ascension]
    return ActionRequest(action=ga.cast_skill(), party=[
        PartyMember(character=load_character('ganyu', level=level, ascension=ascension), constellation=cons),
        PartyMember(character=load_character('xingqiu'))])


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('ganyu')
    assert registration.energy_max == 60 and registration.constellation_id == 3701
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', list(DEFINITION.components))
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert ga.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/ganyu.json'
    data = json.loads(path.read_text())
    data['passive1']['description'] = data['passive1']['description'].replace('20%', '15%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive1'):
        validate_data(tmp_path)


def test_frostflake_two_hits_and_a1_on_next_shot():
    r, first = step(request(), ga.cast_frostflake())
    assert [d.breakdown.skill_multiplier for d in first.damages] == pytest.approx(
        [param('combat1', 'param9'), param('combat1', 'param10')])
    assert state(r).a1 and not state(r).a1_shot
    _, second = step(r, ga.cast_frostflake())
    assert second.damages[0].effective_crit_rate - first.damages[0].effective_crit_rate == pytest.approx(.2)
    assert not state(expire_ganyu(r, 'a1')).a1
    _, low = step(request(ascension=0), ga.cast_frostflake())
    assert low.damages[0].effective_crit_rate < second.damages[0].effective_crit_rate


def test_skill_two_hits_and_c6_window():
    r, result = step(request(6), ga.cast_skill())
    assert len(result.damages) == 2 and state(r).c6
    r, _ = step(r, ga.cast_frostflake())
    assert not state(r).c6


def test_burst_shards_a4_and_c4():
    r, burst = step(request(4), ga.cast_burst())
    period, = burst.periodic_effects
    assert period.effect_id == 'ganyu.burst' and not burst.damages
    r, tick = step(r, ga.cast_shard())
    a4, = [e for e in tick.applied_effects if e.effect_id == 'ganyu.a4']
    assert a4.target_index == 0 and a4.duration == pytest.approx(1)
    assert tick.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param1', 13))
    assert a4.buff.elemental_damage_bonus == {Element.CRYO: pytest.approx(.2)}
    names = {b.name: b for b in collect_character_buffs(r, 0)}
    assert names['西狩'].damage_bonus == pytest.approx(.05)
    assert '西狩' in {b.name for b in collect_character_buffs(r, 1)}
    for _ in range(10):
        r, _ = step(r, ga.cast_shard())
    assert state(r).c4_stacks == 2 and state(expire_ganyu(r, 'c4')).c4_stacks == 0


def test_c1_shred_and_energy_once():
    r, result = step(request(1), ga.cast_frostflake())
    shreds = [e for e in result.applied_effects if e.effect_id == 'ganyu.c1']
    assert len(shreds) == 2 and shreds[0].buff.elemental_resistance_shred == {Element.CRYO: pytest.approx(.15)}
    assert [e.amount for e in result.energy_events if e.reason == '饮露'] == [2]


def test_state_roundtrip():
    s = GanyuState(a1=True, burst=True, burst_level=13, shards=7, c4_stacks=2, c6=True)
    assert GanyuState.model_validate_json(s.model_dump_json()) == s


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(cons, steps, seed=1):
    return simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('ganyu'), constellation=cons),
               PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=steps)], log_mode='full', seed=seed))


def test_battle_shard_cadence_marked_hits_and_misses():
    out = battle(0, [ActionCommand(action='burst'), Wait(frames=1100)])
    assert out.completed, out.error
    hits = [e.frame for e in out.logs if e.kind == 'damage' and e.details['skill'].startswith('降众天华')]
    misses = [e.frame for e in out.logs if e.kind == 'miss' and e.actor == ID]
    assert len(hits) + len(misses) == 50 and hits[0] == 130
    marked = [130 + 90 * i for i in range(10)]
    assert set(marked) <= set(hits) and 10 < len(hits) < 30


def test_battle_lotus_particles_and_frostflake_frames():
    out = battle(0, [ActionCommand(action='skill'), ActionCommand(action='charged_attack'), Wait(frames=400)])
    assert out.completed, out.error
    skill = [e.frame for e in out.logs if e.kind == 'damage' and e.details['skill'].startswith('山泽麟迹')]
    assert skill[1] - skill[0] == 360
    assert len([e for e in out.logs if e.kind == 'particles_spawn' and e.actor == ID]) == 2
    flakes = [e.frame for e in out.logs if e.kind == 'damage' and '霜华' in e.details['skill']]
    assert flakes[1] - flakes[0] == 18


def test_battle_c6_instant_frostflake():
    out = battle(6, [ActionCommand(action='skill'), ActionCommand(action='charged_attack'), Wait(frames=200)])
    assert out.completed, out.error
    start = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'charged_attack'][0]
    first = min(e.frame for e in out.logs if e.kind == 'damage' and '霜华' in e.details['skill'])
    assert first - start == 113 - 83
