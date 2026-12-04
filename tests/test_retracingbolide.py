"""逆飞的流星：描述校验、二件套护盾强效、四件套护盾庇护下普攻 / 重击增伤（显式接口与按帧战斗）。"""
from pathlib import Path
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          artifacts_from_stats, calculate_action, load_character, simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.action_log import TraceCollector
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.artifacts.retracingbolide.definition import MECHANISMS
from gi_simulator.equipment.artifacts.retracingbolide.validation import validate_record
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.keqing import actions as keqing

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
MAIN = dict(sands='attack_percent', goblet='physical_damage_bonus', circlet='crit_damage')
KEQING = 10000042
NAME = '逆飞的流星·护盾庇护'


def build(pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={'retracingbolide': pieces} if pieces else {})


def request(action, pieces=4, shielded=False, active=0):
    return ActionRequest(action=action, shielded=shielded, caster_index=0, active_index=active, party=[
        PartyMember(character=load_character('keqing'), artifacts=build(pieces)),
        PartyMember(character=load_character('zhongli'))])


def bonus(result):
    return result.damages[0].breakdown.damage_bonus_multiplier


def test_registration_record_and_mechanisms():
    assert equipment_registration('artifact:retracingbolide').identity == 15015
    validate_record(read_json('ChineseSimplified/artifacts/retracingbolide.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '护盾强效提高35%。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('pieces,strength', [(0, 0), (1, 0), (2, .35), (4, .35)])
def test_two_piece_shield_strength(pieces, strength):
    found = [b.shield_strength for b in collect_member_buffs(request(keqing.cast_skill(), pieces), 0)
             if b.name == 'retracingbolide 2件套']
    assert sum(found) == pytest.approx(strength)


@pytest.mark.parametrize('action', [keqing.cast_normal_attack(1), keqing.cast_charged_attack()])
@pytest.mark.parametrize('pieces,shielded,extra', [(4, True, .4), (4, False, 0), (2, True, 0)])
def test_four_piece_normal_and_charged_when_shielded(action, pieces, shielded, extra):
    base = bonus(calculate_action(request(action, pieces=pieces)))
    assert bonus(calculate_action(request(action, pieces=pieces, shielded=shielded))) == pytest.approx(base + extra)


@pytest.mark.parametrize('action', [keqing.cast_skill(), keqing.cast_burst(), keqing.cast_low_plunge()])
def test_four_piece_ignores_other_damage_types(action):
    assert bonus(calculate_action(request(action, shielded=True))) == pytest.approx(
        bonus(calculate_action(request(action))))


def test_four_piece_needs_holder_on_field():
    # 护盾只保护场上角色：装备者不在场时（如后台命中）不受保护。
    on = bonus(calculate_action(request(keqing.cast_normal_attack(1), shielded=True)))
    off = bonus(calculate_action(request(keqing.cast_normal_attack(1), shielded=True, active=1)))
    assert on == pytest.approx(off + .4)


def test_trace_names_the_buff_and_keeps_damage():
    r = request(keqing.cast_normal_attack(1), shielded=True)
    plain = calculate_action(r)
    traced = calculate_action(r, explanation=TraceCollector())
    assert plain.damages[0].expected == pytest.approx(traced.damages[0].expected)
    assert any(u.name == NAME for u in traced.damages[0].buff_usages)


def battle(shield):
    party = [PartyMember(character=load_character('keqing'), artifacts=build(4)),
             PartyMember(character=load_character('zhongli'))]
    steps = ([Swap(actor='zhongli'), ActionCommand(action='skill_hold'), Swap(actor='keqing')] if shield else []) + [
        ActionCommand(action='normal'), ActionCommand(action='normal'), ActionCommand(action='skill'), Wait(frames=60)]
    return simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))


def test_battle_bonus_follows_zhongli_shield():
    on, off = battle(True), battle(False)
    assert on.completed, on.error
    assert off.completed, off.error

    def hits(result):
        return [(e.details['skill'], NAME in [u['name'] for u in e.details['buff_usages']])
                for e in result.logs if e.kind == 'damage' and e.actor == KEQING]

    with_shield = hits(on)
    normals = [used for skill, used in with_shield if '云来剑法' in skill]
    skills = [used for skill, used in with_shield if '星斗归位' in skill]
    assert len(normals) == 2 and all(normals)
    assert skills and not any(skills)
    assert not any(used for _, used in hits(off))
