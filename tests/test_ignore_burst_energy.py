"""爆发无视能量（``ignore_burst_energy``）：照常施放、花掉剩余能量，并记录每次爆发差了多少。"""
import json

import pytest

from gi_simulator import (ActionCommand, BattleRequest, PartyMember, Rotation, Wait, load_character, simulate_battle, web)
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.skills.mavuika.models import MavuikaState
from gi_simulator.skills.skirk.models import SkirkState


def battle(character, *, ignore=True, steps=('burst',), **options):
    return simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character(character))], log_mode='full', ignore_burst_energy=ignore,
        normal_attack_energy=False, rotations=[Rotation(steps=[
            *(ActionCommand(action=step) if isinstance(step, str) else step for step in steps), Wait(frames=200)])],
        **options))


def test_short_burst_spends_what_is_left_and_records_the_gap():
    states = {'xingqiu': EquipmentState(energy=30)}
    refused = battle('xingqiu', ignore=False, equipment_states=states)
    assert not refused.completed and 'needs 80 energy, has 30' in refused.error and not refused.burst_energy
    out = battle('xingqiu', equipment_states=states)
    assert out.completed, out.error
    (entry,) = out.burst_energy
    assert (entry.frame, entry.resource, entry.required, entry.available, entry.missing) == (0, '元素能量', 80, 30, 50)
    spent = [e.details for e in out.logs if e.kind == 'energy' and e.details['reason'] == 'burst_cost']
    assert [(e['before'], e['after']) for e in spent] == [(30, 0)]


def test_full_energy_and_cooldown_are_unchanged():
    full, plain = battle('xingqiu'), battle('xingqiu', ignore=False)
    assert full.total_damage == plain.total_damage and full.burst_energy[0].missing == 0
    again = battle('xingqiu', steps=('burst', 'burst'))
    assert not again.completed and 'cooldown' in again.error


@pytest.mark.parametrize('character,state,resource,required,available', [
    ('skirk', SkirkState(subtlety=20), '蛇之狡谋', 50, 20),
    ('mavuika', MavuikaState(spirit=40), '战意', 100, 40),
])
def test_special_resources(character, state, resource, required, available):
    states = {character: state}
    assert not battle(character, ignore=False, character_states=states).completed
    out = battle(character, character_states=states)
    assert out.completed, out.error
    assert out.total_damage > 0
    (entry,) = out.burst_energy
    assert (entry.resource, entry.required, entry.available, entry.missing) == (resource, required, available, required - available)


def test_web_option_reports_each_burst():
    team = json.dumps({'party': [{'character': {'id': 'xingqiu'}}], 'normal_attack_energy': False})
    sequence = json.dumps({'rotations': [{'steps': [{'actor': 'xingqiu', 'actions': ['burst']}, {'wait_seconds': 21},
                                                    {'actor': 'xingqiu', 'actions': ['burst']}]}]})
    stopped = json.loads(web.simulate(team, sequence))['result']
    assert not stopped['completed'] and stopped['burst_energy'] == []
    result = json.loads(web.simulate(team, sequence, json.dumps({'ignore_burst_energy': True})))['result']
    assert result['completed'], result['error']
    assert [entry['missing'] for entry in result['burst_energy']] == [0, 80]
    # 一点能量都没有时没有能量变化，但仍算一次爆发。
    assert [e['change'] for e in result['energy'][0]['events'] if e['reason'] == '施放元素爆发'] == [-80, 0]
    assert json.loads(web.brief(team, sequence, json.dumps({'ignore_burst_energy': True})))['result']['completed']
