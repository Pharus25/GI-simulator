"""染血的骑士道：描述校验、二件套物理增伤、四件套按声明的击败敌人状态给重击增伤，以及按帧战斗。"""
from pathlib import Path
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          artifacts_from_stats, calculate_action, load_character, simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.action_log import TraceCollector
from gi_simulator.equipment.artifacts.bloodstainedchivalry.definition import MECHANISMS, SOURCE
from gi_simulator.equipment.artifacts.bloodstainedchivalry.models import BloodstainedChivalryState
from gi_simulator.equipment.artifacts.bloodstainedchivalry.validation import validate_record
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.keqing import actions as keqing

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
KEQING = 10000042
MAIN = dict(sands='attack_percent', goblet='physical_damage_bonus', circlet='crit_damage')


def build(pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={},
                                sets={'bloodstainedchivalry': pieces} if pieces else {})


def states(defeated):
    if defeated is None:
        return {}
    return {KEQING: EquipmentState(effects={SOURCE: BloodstainedChivalryState(enemy_defeated=defeated)})}


def request(action, pieces=4, defeated=None):
    return ActionRequest(action=action, equipment_states=states(defeated),
                         party=[PartyMember(character=load_character('keqing'), artifacts=build(pieces))])


def bonus(result):
    return result.damages[0].breakdown.damage_bonus_multiplier


def test_registration_record_and_mechanisms():
    assert equipment_registration('artifact:bloodstainedchivalry').identity == 15008
    validate_record(read_json('ChineseSimplified/artifacts/bloodstainedchivalry.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '造成的物理伤害提高25%。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('pieces,extra', [(0, 0.0), (1, 0.0), (2, 0.25), (4, 0.25)])
def test_two_piece_physical_bonus(pieces, extra):
    base = bonus(calculate_action(request(keqing.cast_normal_attack(1), pieces=0)))
    assert bonus(calculate_action(request(keqing.cast_normal_attack(1), pieces=pieces))) == pytest.approx(base + extra)


def test_two_piece_does_not_apply_to_elemental_hits():
    base = bonus(calculate_action(request(keqing.cast_skill(), pieces=0)))
    assert bonus(calculate_action(request(keqing.cast_skill(), pieces=2))) == pytest.approx(base)


@pytest.mark.parametrize('pieces,defeated,extra', [
    (4, None, 0.0), (4, False, 0.0), (4, True, 0.5), (2, True, 0.0),
])
def test_four_piece_charged_bonus_only_when_declared(pieces, defeated, extra):
    base = bonus(calculate_action(request(keqing.cast_charged_attack(), pieces=pieces)))
    got = bonus(calculate_action(request(keqing.cast_charged_attack(), pieces=pieces, defeated=defeated)))
    assert got == pytest.approx(base + extra)


def test_four_piece_does_not_affect_other_damage_types():
    for action in (keqing.cast_normal_attack(1), keqing.cast_skill(), keqing.cast_low_plunge()):
        assert bonus(calculate_action(request(action, defeated=True))) == pytest.approx(
            bonus(calculate_action(request(action, defeated=False))))


def test_trace_names_the_buff_and_keeps_damage():
    r = request(keqing.cast_charged_attack(), defeated=True)
    plain = calculate_action(r)
    traced = calculate_action(r, explanation=TraceCollector())
    assert plain.damages[0].expected == pytest.approx(traced.damages[0].expected)
    assert any(u.name == '染血的骑士道·重击' for u in traced.damages[0].buff_usages)


def battle(defeated):
    member = PartyMember(character=load_character('keqing'), artifacts=build(4))
    r = BattleRequest(party=[member], equipment_states=states(defeated),
                      rotations=[Rotation(steps=[ActionCommand(action='normal'), ActionCommand(action='charged_attack'),
                                                 Wait(frames=30)])], log_mode='full')
    return simulate_battle(r)


def test_battle_charged_bonus_follows_declared_state():
    on, off = battle(True), battle(None)
    assert on.completed, on.error
    assert off.completed, off.error

    def used(result, charged):
        hits = [e for e in result.logs if e.kind == 'damage' and e.actor == KEQING]
        return [('染血的骑士道·重击' in [u['name'] for u in h.details['buff_usages']]) for h in hits
                if ('重击' in h.details['skill']) == charged]

    assert len(used(on, True)) == 2 and all(used(on, True))
    assert used(on, False) and not any(used(on, False))
    assert not any(used(off, True))
    assert on.damage_by_character[KEQING] > off.damage_by_character[KEQING]
