"""沉沦之心：描述校验、二件套水伤、四件套战技后普攻重击增伤窗口与到期。"""
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, artifacts_from_stats, calculate_action, load_character,
                          simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.artifacts.heart_of_depth.definition import MECHANISMS
from gi_simulator.equipment.artifacts.heart_of_depth.mechanics import expire_heart_of_depth
from gi_simulator.equipment.artifacts.heart_of_depth.validation import validate_record
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.xingqiu import actions as xingqiu

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
MAIN = dict(sands='attack_percent', goblet='hydro_damage_bonus', circlet='crit_rate')
XINGQIU = 10000025


def build(pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={'heartofdepth': pieces} if pieces else {})


def request(pieces=4, action=None):
    return ActionRequest(action=action or xingqiu.cast_skill(),
                         party=[PartyMember(character=load_character('xingqiu'), artifacts=build(pieces))])


def step(r, action):
    r = r.model_copy(update={'action': action})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def bonus(result):
    return [u.values.get('damage_bonus') for d in result.damages for u in d.buff_usages or []
            if u.name == '沉沦之心·普攻重击']


def test_registration_record_and_mechanisms():
    assert equipment_registration('artifact:heartofdepth').identity == 15016
    validate_record(read_json('ChineseSimplified/artifacts/heartofdepth.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '获得15%水元素伤害加成。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('pieces,expected', [(0, 0), (2, .15), (4, .15)])
def test_two_piece_hydro_bonus(pieces, expected):
    buffs = [b for b in collect_member_buffs(request(pieces), 0) if b.name.startswith('heartofdepth')]
    assert sum(b.elemental_damage_bonus.get(Element.HYDRO, 0) for b in buffs) == pytest.approx(expected)


def test_skill_opens_window_for_normal_and_charged():
    r, cast = step(request(), xingqiu.cast_skill())
    assert ('heartofdepth.window', 15) in {(e.key, e.duration) for e in cast.state_events}
    assert not bonus(cast)  # 战技伤害本身不属于普攻重击
    r, normal = step(r, xingqiu.cast_normal_attack(1))
    _, charged = step(r, xingqiu.cast_charged_attack())
    assert bonus(normal) == [pytest.approx(.3)] and bonus(charged) == [pytest.approx(.3)] * 2
    expired = expire_heart_of_depth(r, 'xingqiu')
    _, after = step(expired, xingqiu.cast_normal_attack(1))
    assert not bonus(after)


def test_no_window_without_skill_or_four_pieces():
    _, normal = step(request(), xingqiu.cast_normal_attack(1))
    assert not bonus(normal)
    r, _ = step(request(2), xingqiu.cast_skill())
    _, normal = step(r, xingqiu.cast_normal_attack(1))
    assert not bonus(normal)
    with pytest.raises(ValueError):
        expire_heart_of_depth(request(2), 'xingqiu')


def test_battle_window_expires():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('xingqiu'), artifacts=build(4))],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=900)])], log_mode='full'))
    assert out.completed, out.error
    expiry = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'heartofdepth.window']
    assert expiry == [900]
    assert out.final_state['equipment'][str(XINGQIU)]['effects']['artifact:heartofdepth'] == {'active': False}
