"""武器的必定触发开关（``WeaponBuild.always_proc``）：西风、祭礼系列。"""
import json

import pytest
from pydantic import ValidationError

from gi_simulator import (ActionCommand, BattleRequest, PartyMember, Rotation, Swap, Wait, load_character, simulate_battle,
                          web)
from gi_simulator.extensions.registry import equipment
from gi_simulator.models.weapons import WeaponBuild


def battle(character, key, actions, seed=0, *, always=True, extra=(), refinement=1):
    party = [PartyMember(character=load_character(character), weapon=WeaponBuild(key=key, refinement=refinement, always_proc=always)),
             *(PartyMember(character=load_character(name)) for name in extra)]
    return simulate_battle(BattleRequest(party=party, seed=seed, log_mode='full', rotations=[Rotation(steps=[
        *(ActionCommand(action=a) if isinstance(a, str) else a for a in actions), Wait(frames=60)])]))


def particles(out):
    return [e.frame for e in out.logs if e.kind == 'particles_spawn' and e.details['element'] == 'neutral']


def test_supported_weapons():
    names = {key for key, r in equipment().items() if r.always_proc}
    assert names == {f'weapon:{key}' for key in ('favoniussword', 'favoniuslance', 'favoniuscodex', 'favoniuswarbow',
                                                 'favoniusgreatsword', 'sacrificialsword', 'sacrificialfragments',
                                                 'sacrificialgreatsword', 'sacrificialbow', 'swordofdescension', 'prototypearchaic',
                                                 'snowtombedstarsilver', 'dragonspinespear', 'eyeofperception', 'frostbearer',
                                                 'filletblade')}
    offered = {w['key'] for w in json.loads(web.catalog())['weapons'] if w.get('always_proc')}
    assert {f'weapon:{key}' for key in offered} == names
    with pytest.raises(ValidationError, match='always_proc'):
        WeaponBuild(key='mistsplitterreforged', always_proc=True)


def test_favonius_triggers_on_first_hit_without_crit_then_waits_for_cooldown():
    outs = [battle('xingqiu', 'favoniussword', ['normal_attack_1', Wait(frames=60), 'normal_attack_1'], seed)
            for seed in range(8)]
    assert any(not next(e for e in out.logs if e.kind == 'damage').details['critical'] for out in outs)
    for out in outs:
        assert out.completed, out.error
        assert particles(out) == [next(e.frame for e in out.logs if e.kind == 'damage')]
    assert any(not particles(battle('xingqiu', 'favoniussword', ['normal_attack_1'], seed, always=False)) for seed in range(8))


def test_sacrificial_always_resets_once_per_cooldown():
    for seed in range(8):
        assert battle('xingqiu', 'sacrificialsword', ['skill', Wait(frames=10), 'skill'], seed).completed
        third = battle('xingqiu', 'sacrificialsword', ['skill', Wait(frames=10), 'skill', Wait(frames=10), 'skill'], seed)
        assert not third.completed and 'cooldown' in third.error


def test_holder_must_still_be_on_field():
    # 奥兹在场外的攻击不触发西风猎弓。
    out = battle('fischl', 'favoniuswarbow', ['skill', Swap(actor='xingqiu'), Wait(frames=600)], extra=('xingqiu',),
                 refinement=5)
    assert out.completed, out.error
    off = next(e.frame for e in out.logs if e.kind == 'swap')
    hits = [e.frame for e in out.logs if e.kind == 'damage' and e.frame > off + 360]  # 精 5 的 6 秒冷却已过
    assert hits and not [f for f in particles(out) if f > off]
