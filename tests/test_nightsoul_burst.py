"""按帧战斗自动夜魂迸发：纳塔角色人数决定冷却、元素伤害触发、监听者（绘卷、茜特菈莉）与开关。"""
from types import SimpleNamespace

import pytest

from gi_simulator import (ActionCommand, BattleRequest, PartyMember, Rotation, Swap, Wait, artifacts_from_stats,
                          load_character, simulate_battle)
from gi_simulator.battle import nightsoul

CITLALI = 10000107
SCROLL = artifacts_from_stats(main_stats=dict(sands='elemental_mastery', goblet='elemental_mastery',
                                              circlet='elemental_mastery'),
                              substats={}, sets={'scrolloftheheroofcindercity': 4})


def battle(steps, *, party=('citlali', 'xingqiu'), auto=True):
    members = [PartyMember(character=load_character(k), artifacts=SCROLL if k == 'citlali' else None) for k in party]
    return simulate_battle(BattleRequest(party=members, rotations=[Rotation(steps=steps)], log_mode='full',
                                         auto_nightsoul_burst=auto,
                                         equipment_states={'citlali': {'energy': 0}} if 'citlali' in party else {}))


def bursts(out):
    return [e for e in out.logs if e.kind == 'nightsoul_burst']


def test_first_elemental_damage_triggers_and_listeners_react():
    out = battle([ActionCommand(action='skill'), Wait(frames=30)])
    assert out.completed, out.error
    first_damage = next(e.frame for e in out.logs if e.kind == 'damage')
    assert [e.frame for e in bursts(out)] == [first_damage]
    events = [e for e in out.logs if e.kind == 'reaction_event' and e.details['event']['kind'] == 'nightsoul_burst']
    assert len(events) == 1 and events[0].details['event']['source_id'] == CITLALI
    scroll = [e for e in out.logs if e.kind == 'energy' and e.actor == CITLALI and e.details['reason'] != 'particle_pickup']
    assert scroll and scroll[0].details['after'] - scroll[0].details['before'] == pytest.approx(6)
    # 茜特菈莉突破四：夜魂迸发恢复 4 点夜魂值（战技 24 点 + 4）。
    assert any(e.kind == 'mechanism' and e.details['trace']['mechanism_id'] == 'character:citlali.a4_nightsoul'
               for e in out.logs)
    assert any('Nightsoul Burst triggers' in a for a in out.assumptions)


def test_cooldown_with_one_natlan_member_and_any_member_can_trigger():
    out = battle([ActionCommand(action='skill'), Swap(actor='xingqiu'), ActionCommand(action='skill'),
                  Wait(frames=1150), ActionCommand(action='normal'), Swap(actor='citlali'),
                  ActionCommand(action='normal'), Wait(frames=60)])
    assert out.completed, out.error
    frames = [e.frame for e in bursts(out)]
    assert len(frames) == 2 and frames[1] - frames[0] >= 18 * 60
    # 行秋的水元素战技在冷却内，不触发；物理普攻永远不触发。
    assert all(e.details['element'] != 'none' for e in bursts(out))


def test_disabled_or_no_natlan_member():
    assert not bursts(battle([ActionCommand(action='skill'), Wait(frames=30)], auto=False))
    out = battle([ActionCommand(action='skill'), Wait(frames=30)], party=('xingqiu', 'shenhe'))
    assert out.completed and not bursts(out)
    assert not any('Nightsoul Burst' in a for a in out.assumptions)


@pytest.mark.parametrize('count,seconds', [(1, 18), (2, 12), (3, 9), (4, 9)])
def test_cooldown_by_natlan_count(monkeypatch, count, seconds):
    monkeypatch.setattr(nightsoul, 'natlan_members', lambda party: count)
    logs, assumed, gates = [], [], {}
    stub = SimpleNamespace(
        config=SimpleNamespace(auto_nightsoul_burst=True), world=SimpleNamespace(party=[]), frame=100,
        assume=assumed.append, log=lambda *a, **k: logs.append((a, k)),
        ready=lambda owner, key: stub.frame >= gates.get((owner, key), -1),
        gate=lambda owner, key, frames, *, inclusive=False: gates.__setitem__((owner, key), stub.frame + frames + (1 if inclusive else 0)),
        schedule=lambda frame, callback: None)
    trigger = nightsoul.NightsoulBurst(stub)
    assert trigger.cooldown == seconds * 60
    trigger.observe(1, 'physical')
    trigger.observe(1, 'none')
    assert not logs
    trigger.observe(1, 'pyro')
    trigger.observe(1, 'hydro')
    assert len(logs) == 1
    stub.frame += seconds * 60
    trigger.observe(1, 'geo')
    assert len(logs) == 2
