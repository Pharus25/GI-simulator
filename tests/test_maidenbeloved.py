"""被怜爱的少女：描述校验、二件套治疗加成、四件套施放战技 / 爆发的全队受治疗加成、不叠加与按帧到期。"""
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, artifacts_from_stats, calculate_action, load_character,
                          simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.effects import active_buffs
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.artifacts.maidenbeloved.definition import MECHANISMS
from gi_simulator.equipment.artifacts.maidenbeloved.validation import validate_record
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.bennett import actions as bennett
from gi_simulator.skills.xingqiu import actions as xingqiu

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
MAIN = dict(sands='hp_percent', goblet='hp_percent', circlet='crit_rate')
BENNETT, XQ = 10000032, 10000025
NAME = '被怜爱的少女·受治疗加成'


def build(pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={'maidenbeloved': pieces} if pieces else {})


def request(pieces=4, partner_pieces=0, action=None, active=0):
    return ActionRequest(action=action or bennett.cast_burst(), caster_index=0, active_index=active, party=[
        PartyMember(character=load_character('bennett'), artifacts=build(pieces)),
        PartyMember(character=load_character('xingqiu'), artifacts=build(partner_pieces))])


def incoming(r, index):
    return [b.incoming_healing_bonus for b in active_buffs(r.party[index].buffs) if b.name == NAME]


def test_registration_record_and_mechanisms():
    assert equipment_registration('artifact:maidenbeloved').identity == 14004
    validate_record(read_json('ChineseSimplified/artifacts/maidenbeloved.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '角色造成的治疗效果提升15%。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('pieces,bonus', [(0, 0), (1, 0), (2, 15), (4, 15)])
def test_two_piece_healing_bonus(pieces, bonus):
    found = [b.healing_bonus for b in collect_member_buffs(request(pieces), 0) if b.name == 'maidenbeloved 2件套']
    assert sum(found) == pytest.approx(bonus / 100)


@pytest.mark.parametrize('action', [bennett.cast_burst(), bennett.cast_skill()])
def test_four_piece_party_incoming_healing_on_skill_or_burst(action):
    r = request(4, action=action)
    result = calculate_action(r)
    effects = [e for e in result.applied_effects if e.effect_id == 'maidenbeloved']
    assert [e.target_index for e in effects] == [0, 1] and {e.duration for e in effects} == {10}
    r = apply_action_result(r, result)
    assert incoming(r, 0) == [pytest.approx(.2)] and incoming(r, 1) == [pytest.approx(.2)]


@pytest.mark.parametrize('pieces,action,active', [
    (2, bennett.cast_burst(), 0),          # 只有两件
    (4, bennett.cast_normal_attack(1), 0),  # 不是战技 / 爆发
    (4, bennett.cast_burst(), 1),          # 装备者不在场（gcsim 要求 Active() == 装备者）
])
def test_no_party_effect_otherwise(pieces, action, active):
    result = calculate_action(request(pieces, action=action, active=active))
    assert not [e for e in result.applied_effects if e.effect_id == 'maidenbeloved']


def test_multiple_holders_do_not_stack():
    r = request(4, 4)
    r = apply_action_result(r, calculate_action(r))
    r2 = r.model_copy(deep=True, update={'action': xingqiu.cast_skill(), 'caster_index': 1, 'active_index': 1})
    # 两份效果属于同一互斥组，只生效一份。
    r2 = apply_action_result(r2, calculate_action(r2))
    for index in (0, 1):
        assert incoming(r2, index) == [pytest.approx(.2)]


def battle(pieces):
    party = [PartyMember(character=load_character('bennett'), artifacts=build(pieces)),
             PartyMember(character=load_character('xingqiu'))]
    r = BattleRequest(party=party, health_states={XQ: {'current': 3000, 'maximum': 10222}},
                      rotations=[Rotation(steps=[ActionCommand(action='burst'), Swap(actor='xingqiu'),
                                                 Wait(frames=700)])], log_mode='full')
    return simulate_battle(r)


def test_battle_heal_raised_and_effect_expires_after_ten_seconds():
    on, off = battle(4), battle(2)
    assert on.completed, on.error
    assert off.completed, off.error

    def heals(result):
        return {e.frame: e.details['amount'] for e in result.logs if e.kind == 'healing' and e.details['target'] == XQ}

    heal_on, heal_off = heals(on), heals(off)
    assert heal_on and heal_on.keys() == heal_off.keys()
    for frame, amount in heal_on.items():
        assert frame < 600
        # 二件套 15% 治疗加成两边相同；四件套再加 20% 受治疗加成（加算）。
        assert amount == pytest.approx(heal_off[frame] * (1 + .15 + .2) / (1 + .15))
    ops = [(e.frame, e.details['operation']) for e in on.logs
           if e.kind == 'buff' and e.details.get('effect') == 'maidenbeloved']
    assert ops == [(0, 'refresh')] * 2 + [(600, 'expire')] * 2
    assert not [e for e in off.logs if e.kind == 'buff' and e.details.get('effect') == 'maidenbeloved']
