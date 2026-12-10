"""平息鸣雷的尊者：描述校验、二件套未模拟说明、四件套按敌人雷元素附着增伤与按帧战斗。"""
from pathlib import Path
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, HitContext, PartyMember, Rotation, Swap,
                          Wait, artifacts_from_stats, calculate_action, load_character, simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.action_log import TraceCollector
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.artifacts.thundersoother.definition import MECHANISMS
from gi_simulator.equipment.artifacts.thundersoother.validation import validate_record
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.keqing import actions as keqing

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
MAIN = dict(sands='attack_percent', goblet='electro_damage_bonus', circlet='crit_damage')


def build(pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={'thundersoother': pieces} if pieces else {})


def request(pieces=4, auras=None):
    contexts = None if auras is None else [HitContext(enemy_auras=auras)]
    return ActionRequest(action=keqing.cast_skill(), hit_contexts=contexts,
                         party=[PartyMember(character=load_character('keqing'), artifacts=build(pieces))])


def dmg_bonus(result):
    return result.damages[0].breakdown.damage_bonus_multiplier


def test_registration_record_and_mechanisms():
    assert equipment_registration('artifact:thundersoother').identity == 14002
    validate_record(read_json('ChineseSimplified/artifacts/thundersoother.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '雷元素抗性提高40%。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('pieces', [0, 2, 4])
def test_two_piece_has_no_static_damage_buff(pieces):
    r = request(pieces)
    found = [b for b in collect_member_buffs(r, 0) if b.name.startswith('thundersoother')]
    assert found == []


@pytest.mark.parametrize('auras,extra', [
    ([], 0.0),
    (['hydro'], 0.0),
    (['quicken'], 0.0),
    (['electro'], 0.35),
    (['electro', 'hydro'], 0.35),
    (['electro', 'quicken'], 0.35),
])
def test_four_piece_damage_bonus_by_enemy_aura(auras, extra):
    base = dmg_bonus(calculate_action(request(auras=[])))
    assert dmg_bonus(calculate_action(request(auras=auras))) == pytest.approx(base + extra)


def test_unknown_aura_and_two_piece_give_no_bonus():
    base = dmg_bonus(calculate_action(request(auras=[])))
    assert dmg_bonus(calculate_action(request())) == pytest.approx(base)
    assert dmg_bonus(calculate_action(request(2, auras=['electro']))) == pytest.approx(base)


def test_trace_does_not_change_damage():
    r = request(4, auras=['electro'])
    plain = calculate_action(r)
    traced = calculate_action(r, explanation=TraceCollector())
    assert plain.damages[0].expected == pytest.approx(traced.damages[0].expected)
    assert any(u.name == '平息鸣雷的尊者·雷元素影响' for u in traced.damages[0].buff_usages)


def battle(pieces):
    keqing_member = PartyMember(character=load_character('keqing'), artifacts=build(pieces))
    r = BattleRequest(party=[keqing_member, PartyMember(character=load_character('fischl'))],
                      rotations=[Rotation(steps=[
                          Swap(actor='fischl'), ActionCommand(action='skill'),
                          Swap(actor='keqing'), ActionCommand(action='skill'), ActionCommand(action='skill'),
                          Wait(frames=30),
                      ])], log_mode='full')
    return simulate_battle(r)


def test_battle_electro_aura_gets_four_piece_bonus():
    out = battle(4)
    assert out.completed, out.error
    hits = [e for e in out.logs if e.kind == 'damage' and e.actor == 10000042]
    assert len(hits) == 2
    for hit in hits:
        assert '平息鸣雷的尊者·雷元素影响' in [u['name'] for u in hit.details['buff_usages']]
    plain = battle(2)
    hits2 = [e for e in plain.logs if e.kind == 'damage' and e.actor == 10000042]
    for hit in hits2:
        assert '平息鸣雷的尊者·雷元素影响' not in [u['name'] for u in hit.details['buff_usages']]
    assert out.damage_by_character[10000042] > plain.damage_by_character[10000042]
