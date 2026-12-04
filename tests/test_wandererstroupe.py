"""流浪大地的乐团：描述校验、二件套精通、四件套法器 / 弓角色重击增伤（近战角色无效）与按帧战斗。"""
from pathlib import Path
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          artifacts_from_stats, calculate_action, load_character, simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.artifacts.wandererstroupe.definition import MECHANISMS
from gi_simulator.equipment.artifacts.wandererstroupe.validation import validate_record
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.amber import actions as amber
from gi_simulator.skills.keqing import actions as keqing
from gi_simulator.skills.mona import actions as mona

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
MAIN = dict(sands='attack_percent', goblet='attack_percent', circlet='crit_damage')
NAME = '流浪大地的乐团·重击'


def build(pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={'wandererstroupe': pieces} if pieces else {})


def request(key, action, pieces=4):
    return ActionRequest(action=action, party=[PartyMember(character=load_character(key), artifacts=build(pieces))])


def bonus(result):
    return result.damages[0].breakdown.damage_bonus_multiplier


def test_registration_record_and_mechanisms():
    assert equipment_registration('artifact:wandererstroupe').identity == 15003
    validate_record(read_json('ChineseSimplified/artifacts/wandererstroupe.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '元素精通提高80点。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('pieces,mastery', [(0, 0), (1, 0), (2, 80), (4, 80)])
def test_two_piece_elemental_mastery(pieces, mastery):
    found = [b.elemental_mastery for b in collect_member_buffs(request('mona', mona.cast_charged_attack(), pieces), 0)
             if b.name == 'wandererstroupe 2件套']
    assert sum(found) == mastery


@pytest.mark.parametrize('key,action', [('mona', mona.cast_charged_attack()), ('amber', amber.cast_charged_attack())])
@pytest.mark.parametrize('pieces,extra', [(4, .35), (2, 0)])
def test_catalyst_and_bow_charged_bonus(key, action, pieces, extra):
    assert bonus(calculate_action(request(key, action, pieces))) == pytest.approx(
        bonus(calculate_action(request(key, action, 0))) + extra)


def test_other_damage_types_and_melee_get_nothing():
    assert bonus(calculate_action(request('mona', mona.cast_normal_attack(1)))) == pytest.approx(
        bonus(calculate_action(request('mona', mona.cast_normal_attack(1), 0))))
    # 刻晴（单手剑）：四件套不生效。
    assert bonus(calculate_action(request('keqing', keqing.cast_charged_attack()))) == pytest.approx(
        bonus(calculate_action(request('keqing', keqing.cast_charged_attack(), 0))))
    assert not [b for b in collect_member_buffs(request('keqing', keqing.cast_charged_attack()), 0) if b.name == NAME]


def test_battle_mona_charged_attack_gets_bonus():
    r = BattleRequest(party=[PartyMember(character=load_character('mona'), artifacts=build(4))],
                      rotations=[Rotation(steps=[ActionCommand(action='normal'), ActionCommand(action='charged_attack'),
                                                 Wait(frames=60)])], log_mode='full')
    out = simulate_battle(r)
    assert out.completed, out.error
    hits = [(e.details['skill'], NAME in [u['name'] for u in e.details['buff_usages']])
            for e in out.logs if e.kind == 'damage']
    assert any(used for skill, used in hits if '重击' in skill)
    assert not any(used for skill, used in hits if '重击' not in skill)
