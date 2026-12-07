"""来歆余响：描述校验、二件套攻击力、四件套幽谷祝祀（递增概率判定、0.2 秒间隔、0.05 秒窗口、追加攻击力 70% 基础伤害）。"""
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, HitContext, PartyMember, Rotation,
                          apply_action_result, artifacts_from_stats, calculate_action, load_character,
                          simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import collect_member_buffs, resolve_member_stats
from gi_simulator.equipment.artifacts.echoesofanoffering.definition import MECHANISMS, WINDOW_KEY, ICD_KEY
from gi_simulator.equipment.artifacts.echoesofanoffering.mechanics import expire_in_place
from gi_simulator.equipment.artifacts.echoesofanoffering.models import (EchoesOfAnOfferingInputs,
                                                                         EchoesOfAnOfferingState)
from gi_simulator.equipment.artifacts.echoesofanoffering.validation import validate_record
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.keqing import actions as keqing

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
MAIN = dict(sands='attack_percent', goblet='electro_damage_bonus', circlet='crit_damage')
KEQING = 10000042
SOURCE = 'artifact:echoesofanoffering'
NAME = '来歆余响·幽谷祝祀'


def build(pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={'echoesofanoffering': pieces} if pieces else {})


def request(pieces=4, *, active=0, state=None):
    states = {KEQING: EquipmentState(effects={SOURCE: state})} if state is not None else {}
    return ActionRequest(action=keqing.cast_normal_attack(1), active_index=active, caster_index=0,
                         equipment_states=states, party=[
        PartyMember(character=load_character('keqing'), artifacts=build(pieces)),
        PartyMember(character=load_character('zhongli'))])


def step(r, action, proc=None):
    r = r.model_copy(deep=True, update={'action': action})
    if proc is not None:
        r.hit_contexts = [HitContext(equipment_inputs={KEQING: {SOURCE: EchoesOfAnOfferingInputs(proc=proc)}})]
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.equipment_states.get(KEQING, EquipmentState()).effect(SOURCE)


def added(result):
    return sum(u.values['additive_base_damage'] for d in result.damages for u in d.buff_usages if u.name == NAME)


def test_registration_record_and_mechanisms():
    assert equipment_registration(SOURCE).identity == 15024
    validate_record(read_json('ChineseSimplified/artifacts/echoesofanoffering.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '攻击力提高18%。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('pieces,bonus', [(0, 0), (1, 0), (2, .18), (4, .18)])
def test_two_piece_attack(pieces, bonus):
    found = [b.attack_percent for b in collect_member_buffs(request(pieces), 0) if b.name == '来歆余响·2件套']
    assert sum(found) == pytest.approx(bonus)


def test_roll_requires_outcome():
    with pytest.raises(ValueError, match='proc'):
        calculate_action(request())


def test_success_adds_seventy_percent_attack_and_opens_window():
    r = request()
    attack = resolve_member_stats(r, 0)['attack']
    plain = calculate_action(request(2)).damages[0].expected
    r, result = step(r, keqing.cast_normal_attack(1), proc=True)
    assert added(result) == pytest.approx(.7 * attack)
    assert result.damages[0].expected > plain
    s = state(r)
    assert (s.window, s.ready, s.chance) == (True, False, pytest.approx(.36))
    # 0.05 秒窗口内的普攻命中不再判定，直接追加。
    _, again = step(r, keqing.cast_normal_attack(2))
    assert added(again) == pytest.approx(.7 * attack)
    r = r.model_copy(deep=True)
    expire_in_place(state(r), WINDOW_KEY)
    _, blocked = step(r, keqing.cast_normal_attack(2))
    assert added(blocked) == 0  # 判定间隔未就绪


def test_failures_raise_chance_until_guaranteed():
    r = request()
    for chance in (.56, .76, .96, 1.16):
        r, result = step(r, keqing.cast_normal_attack(1), proc=False)
        assert added(result) == 0 and state(r).chance == pytest.approx(chance)
        r = r.model_copy(deep=True)
        expire_in_place(state(r), ICD_KEY)
    # 概率超过 100%：不需要判定结果。
    r, result = step(r, keqing.cast_normal_attack(1))
    assert added(result) > 0 and state(r).chance == pytest.approx(.36)


@pytest.mark.parametrize('action', [keqing.cast_charged_attack(), keqing.cast_skill(), keqing.cast_low_plunge()])
def test_only_normal_attacks(action):
    r, result = step(request(state=EchoesOfAnOfferingState(window=True)), action)
    assert added(result) == 0


def test_needs_four_pieces_and_holder_on_field():
    _, result = step(request(2), keqing.cast_normal_attack(1))
    assert added(result) == 0
    _, result = step(request(active=1, state=EchoesOfAnOfferingState(window=True)), keqing.cast_normal_attack(1))
    assert added(result) == 0


def battle(seed):
    party = [PartyMember(character=load_character('keqing'), artifacts=build(4)),
             PartyMember(character=load_character('zhongli'))]
    steps = [ActionCommand(action='normal') for _ in range(20)]
    return simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full', seed=seed))


def test_battle_rolls_with_rising_chance():
    procs = []
    for seed in range(40):
        result = battle(seed)
        assert result.completed, result.error
        hits = [NAME in [u['name'] for u in e.details['buff_usages']] for e in result.logs
                if e.kind == 'damage' and e.actor == KEQING]
        procs.append(sum(hits) / len(hits))
        assert battle(seed).total_damage == result.total_damage  # 同种子确定
    # 递增概率下长期触发率约为 1/(期望判定次数)≈ 0.5 以上，且不同种子结果不同。
    assert .35 < sum(procs) / len(procs) < .8
    assert len(set(procs)) > 1
