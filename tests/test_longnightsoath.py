"""长夜之誓：描述校验、二件套下落增伤、四件套永照的流辉（下落 / 重击 / 战技 1 / 2 / 2 层、各自 1 秒间隔、5 层独立计时、满层替换最早一层）。"""
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, artifacts_from_stats, calculate_action, load_character,
                          simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.equipment.artifacts.longnightsoath.definition import MECHANISMS
from gi_simulator.equipment.artifacts.longnightsoath.mechanics import ICD_PREFIX, expire_in_place, slot_key
from gi_simulator.equipment.artifacts.longnightsoath.validation import validate_record
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.keqing import actions as keqing

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
MAIN = dict(sands='attack_percent', goblet='electro_damage_bonus', circlet='crit_damage')
KEQING, XIAO = 10000042, 10000026
SOURCE = 'artifact:longnightsoath'


def build(pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={'longnightsoath': pieces} if pieces else {})


def request(pieces=4, *, active=0):
    return ActionRequest(action=keqing.cast_skill(), active_index=active, caster_index=0, party=[
        PartyMember(character=load_character('keqing'), artifacts=build(pieces)),
        PartyMember(character=load_character('zhongli'))])


def step(r, action, **update):
    r = r.model_copy(deep=True, update={'action': action, **update})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.equipment_states.get(KEQING, EquipmentState()).effect(SOURCE)


def expire(r, key):
    r = r.model_copy(deep=True)
    expire_in_place(state(r), key)
    return r


def stacks(r):
    return sum(state(r).slots)


def plunge_bonus(r):
    result = calculate_action(r.model_copy(update={'action': keqing.cast_low_plunge()}))
    return sum(u.values.get('damage_bonus', 0) for u in result.damages[0].buff_usages if u.name.startswith('长夜之誓'))


def test_registration_record_and_mechanisms():
    assert equipment_registration(SOURCE).identity == 15039
    validate_record(read_json('ChineseSimplified/artifacts/longnightsoath.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '下落攻击造成的伤害提升25%。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('pieces,bonus', [(0, 0), (1, 0), (2, .25), (4, .25)])
def test_two_piece_plunge(pieces, bonus):
    assert plunge_bonus(request(pieces)) == pytest.approx(bonus)


def test_sources_grant_stacks_with_separate_intervals():
    r, _ = step(request(), keqing.cast_skill())
    assert stacks(r) == 2
    r, _ = step(r, keqing.cast_skill())
    assert stacks(r) == 2  # 战技 1 秒内不再叠层
    r, _ = step(r, keqing.cast_low_plunge())
    assert stacks(r) == 3  # 下落的间隔独立
    r, _ = step(r, keqing.cast_charged_attack())
    assert stacks(r) == 5
    assert plunge_bonus(r) == pytest.approx(.25 + .75)
    for action in (keqing.cast_normal_attack(1), keqing.cast_burst()):
        before = state(r)
        r, _ = step(r, action)
        assert state(r) == before


def test_full_stacks_replace_the_oldest_and_expire_independently():
    r, _ = step(request(), keqing.cast_skill())  # 槽位 0、1
    r, _ = step(r, keqing.cast_charged_attack())  # 槽位 2、3
    r, _ = step(r, keqing.cast_low_plunge())  # 槽位 4
    assert state(r).next_slot == 0
    r, _ = step(expire(r, ICD_PREFIX + 'skill'), keqing.cast_skill())
    assert stacks(r) == 5 and state(r).next_slot == 2  # 替换最早的两层（槽位 0、1）并重新计时
    r = expire(r, slot_key(2))
    assert stacks(r) == 4 and plunge_bonus(r) == pytest.approx(.25 + .6)


def test_needs_four_pieces_and_holder_on_field():
    r, _ = step(request(2), keqing.cast_skill())
    assert stacks(r) == 0
    r, _ = step(request(active=1), keqing.cast_skill(), active_index=1)
    assert stacks(r) == 0


def test_battle_xiao_plunges_stack_once_per_second():
    party = [PartyMember(character=load_character('xiao'), artifacts=build(4)),
             PartyMember(character=load_character('zhongli'))]
    steps = [ActionCommand(action='burst')] + [ActionCommand(action='high_plunge')] * 6 + [Wait(frames=400),
                                                                                           ActionCommand(action='high_plunge')]
    result = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))
    assert result.completed, result.error
    seen = [next((int(u['name'].rsplit('×', 1)[1]) for u in e.details['buff_usages'] if '流辉' in u['name']), 0)
            for e in result.logs if e.kind == 'damage' and e.actor == XIAO and '坠地' in e.details['skill']]
    assert seen[0] == 0 and max(seen) == 5 and seen == sorted(seen[:-1]) + seen[-1:]
    assert seen[-1] < 5  # 6 秒后各层依次到期
