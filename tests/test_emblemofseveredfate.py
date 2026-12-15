"""绝缘之旗印：描述校验、二件套充能、四件套按充能效率的爆发增伤与上限。"""
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, PartyMember, Rotation, Wait,
                          artifacts_from_stats, calculate_action, load_character, simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.equipment.artifacts.emblem.definition import MECHANISMS
from gi_simulator.equipment.artifacts.emblem.validation import validate_record
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.xingqiu import actions as xingqiu

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
MAIN = dict(sands='energy_recharge', goblet='hydro_damage_bonus', circlet='crit_rate')


def build(pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={'emblemofseveredfate': pieces} if pieces else {})


def request(pieces=4, action=None, extra_er=0):
    member = PartyMember(character=load_character('xingqiu'), artifacts=build(pieces))
    if extra_er:
        member.buffs.append(Buff(name='test ER', energy_recharge=extra_er))
    r = ActionRequest(action=action or xingqiu.cast_burst(), party=[member])
    return r


def emblem_bonus(result):
    return sum(u.values.get('damage_bonus', 0) for d in result.damages for u in d.buff_usages or []
               if u.name == '绝缘之旗印·爆发增伤') / max(1, len(result.damages))


def test_registration_record_and_mechanisms():
    assert equipment_registration('artifact:emblemofseveredfate').identity == 15020
    validate_record(read_json('ChineseSimplified/artifacts/emblemofseveredfate.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '元素充能效率提高20%。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('pieces,er', [(0, 0), (2, .2), (4, .2)])
def test_two_piece_energy_recharge(pieces, er):
    assert resolve_member_stats(request(pieces), 0)['energy_recharge'] == pytest.approx(
        resolve_member_stats(request(0), 0)['energy_recharge'] + er)


def burst_tick_request(pieces=4, extra_er=0):
    from gi_simulator import apply_action_result
    r = request(pieces, extra_er=extra_er)
    r = apply_action_result(r, calculate_action(r))
    return r.model_copy(update={'action': xingqiu.cast_sword_rain()})


@pytest.mark.parametrize('extra_er,expected', [(0, None), (60, None), (500, .75)])
def test_four_piece_scales_with_energy_recharge_and_caps(extra_er, expected):
    r = burst_tick_request(extra_er=extra_er)
    er = resolve_member_stats(r, 0)['energy_recharge']
    result = calculate_action(r)
    assert emblem_bonus(result) == pytest.approx(expected if expected is not None else .25 * er)


def test_four_piece_only_for_burst_damage_and_four_pieces():
    skill = calculate_action(request(action=xingqiu.cast_skill()))
    assert emblem_bonus(skill) == 0
    assert emblem_bonus(calculate_action(burst_tick_request(pieces=2))) == 0


def test_battle_sword_rain_uses_emblem():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('xingqiu'), artifacts=build(4))],
        rotations=[Rotation(steps=[ActionCommand(action='burst'), ActionCommand(action='normal'), Wait(frames=40)])],
        log_mode='attacks'))
    assert out.completed, out.error
    usages = {u['name'] for e in out.logs if e.kind == 'damage' for u in e.details.get('buff_usages', [])}
    assert '绝缘之旗印·爆发增伤' in usages


def test_four_piece_ignores_converted_energy_recharge():
    """按面板换算出的充能（``Buff.extra``，如西福斯的月光）不计入爆发增伤，同 gcsim ``NonExtraStat``。"""
    r = burst_tick_request()
    bonus = emblem_bonus(calculate_action(r))
    er = resolve_member_stats(r, 0)['energy_recharge']
    r.party[0].buffs.append(Buff(name='extra ER', energy_recharge=60, extra=True))
    assert resolve_member_stats(r, 0)['energy_recharge'] == pytest.approx(er + .6)
    assert emblem_bonus(calculate_action(r)) == pytest.approx(bonus) == pytest.approx(.25 * er)


def test_four_piece_reads_live_energy_recharge_under_stat_snapshot():
    """gcsim 的四件套是 AttackMod，命中时读取充能：锁面板的爆发（如旋火轮）也按当前充能计算。"""
    from gi_simulator.engine.snapshots import capture_stat_snapshot
    r = burst_tick_request()
    snapshot = capture_stat_snapshot(r, 0)
    er = resolve_member_stats(r, 0)['energy_recharge']
    r.party[0].buffs.append(Buff(name='later ER', energy_recharge=40))
    locked = r.model_copy(update={'stat_snapshot': snapshot})
    assert resolve_member_stats(locked, 0)['energy_recharge'] == pytest.approx(er)
    assert emblem_bonus(calculate_action(locked)) == pytest.approx(.25 * (er + .4))
