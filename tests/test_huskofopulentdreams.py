"""华馆梦醒形骸记：描述校验、二件套防御力、四件套「问答」（在场岩元素命中叠层、0.3 秒间隔、后台每 3 秒叠层、6 秒未获得损失一层）。"""
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, artifacts_from_stats, calculate_action, load_character,
                          simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.artifacts.huskofopulentdreams.definition import MECHANISMS, ICD_KEY, DECAY_KEY
from gi_simulator.equipment.artifacts.huskofopulentdreams.mechanics import expire_in_place
from gi_simulator.equipment.artifacts.huskofopulentdreams.models import HuskOfOpulentDreamsState
from gi_simulator.equipment.artifacts.huskofopulentdreams.validation import validate_record
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.zhongli import actions as zhongli

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
MAIN = dict(sands='defense_percent', goblet='geo_damage_bonus', circlet='crit_damage')
ZHONGLI = 10000030
SOURCE = 'artifact:huskofopulentdreams'


def build(pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={'huskofopulentdreams': pieces} if pieces else {})


def request(pieces=4, *, active=0):
    return ActionRequest(action=zhongli.cast_skill(), active_index=active, caster_index=0, party=[
        PartyMember(character=load_character('zhongli'), artifacts=build(pieces)),
        PartyMember(character=load_character('bennett'))])


def step(r, action, **update):
    r = r.model_copy(deep=True, update={'action': action, **update})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.equipment_states.get(ZHONGLI, EquipmentState()).effect(SOURCE)


def curiosity(r):
    found = [b for b in collect_member_buffs(r, 0) if '问答' in b.name]
    return (found[0].defense_percent, found[0].elemental_damage_bonus[Element.GEO]) if found else (0, 0)


def test_registration_record_and_mechanisms():
    assert equipment_registration(SOURCE).identity == 15021
    validate_record(read_json('ChineseSimplified/artifacts/huskofopulentdreams.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '防御力提高30%。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('pieces,bonus', [(0, 0), (1, 0), (2, .3), (4, .3)])
def test_two_piece_defense(pieces, bonus):
    found = [b.defense_percent for b in collect_member_buffs(request(pieces), 0) if b.name == '华馆梦醒形骸记·2件套']
    assert sum(found) == pytest.approx(bonus)


def test_geo_hits_stack_with_interval_up_to_four():
    r, first = step(request(), zhongli.cast_skill())
    assert not any('问答' in u.name for u in first.damages[0].buff_usages)  # 命中后才获得
    assert state(r).stacks == 1 and curiosity(r) == pytest.approx((.06, .06))
    r, _ = step(r, zhongli.cast_skill())
    assert state(r).stacks == 1  # 0.3 秒内不再叠层
    for expected in (2, 3, 4, 4):
        r = r.model_copy(deep=True)
        expire_in_place(state(r), ICD_KEY)
        r, _ = step(r, zhongli.cast_skill())
        assert state(r).stacks == expected
    assert curiosity(r) == pytest.approx((.24, .24))


def test_physical_hits_off_field_and_two_pieces_do_not_stack():
    r, _ = step(request(), zhongli.cast_normal(1))
    assert state(r).stacks == 0
    r, _ = step(request(active=1), zhongli.cast_skill())
    assert state(r).stacks == 0
    r, _ = step(request(2), zhongli.cast_skill())
    assert state(r).stacks == 0


def test_decay_removes_one_stack_and_reports_remaining():
    s = HuskOfOpulentDreamsState(stacks=2)
    assert expire_in_place(s, DECAY_KEY) is True and s.stacks == 1
    assert expire_in_place(s, DECAY_KEY) is False and s.stacks == 0


def battle(steps, *, lead='zhongli'):
    party = [PartyMember(character=load_character('zhongli'), artifacts=build(4)),
             PartyMember(character=load_character('bennett'))]
    if lead == 'bennett':
        party.reverse()
    result = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))
    assert result.completed, result.error
    return result


def stacks_on_hold(result):
    return [next((int(u['name'].rsplit('×', 1)[1]) for u in e.details['buff_usages'] if '问答' in u['name']), 0)
            for e in result.logs if e.kind == 'damage' and e.actor == ZHONGLI and '长按' in e.details['skill']]


def test_battle_off_field_gains_every_three_seconds_then_decays_on_field():
    # 开场在后台：第 3、6、9 秒各一层；第 10 秒登场后不再获得（不产生岩脊，没有岩元素命中），第 15 秒（上次获得后 6 秒）损失一层。
    result = battle([Wait(frames=600), Swap(actor='zhongli'), ActionCommand(action='normal'), Wait(frames=300),
                     ActionCommand(action='skill_hold[nostele=1]'), Wait(frames=60)], lead='bennett')
    gains = [e.frame for e in result.logs if e.kind == 'artifact_effect' and e.actor == ZHONGLI]
    assert gains == [180, 360, 540]
    assert stacks_on_hold(result) == [2]
    decay = [e.frame for e in result.logs if e.kind == 'state_expire' and e.details['key'] == DECAY_KEY]
    assert decay[0] == 900


def test_battle_returning_cancels_off_field_timer_and_next_exit_restarts_it():
    result = battle([ActionCommand(action='skill_hold[nostele=1]'), Swap(actor='bennett'), Wait(frames=100),
                     Swap(actor='zhongli'), Swap(actor='bennett'), Wait(frames=400)])
    exits = [e.frame for e in result.logs if e.kind == 'swap' and e.actor == 10000032]
    gains = [e.frame for e in result.logs if e.kind == 'artifact_effect' and e.actor == ZHONGLI]
    assert len(exits) == 2  # 第一次退场 3 秒后装备者已回到场上，不获得
    assert gains == [exits[1] + 180, exits[1] + 360]
    hold = next(e.frame for e in result.logs if e.kind == 'damage' and e.actor == ZHONGLI)
    decay = [e.frame for e in result.logs if e.kind == 'state_expire' and e.details['key'] == DECAY_KEY]
    assert decay == [hold + 360]  # 战技命中后 6 秒内没有获得：损失一层（之后的后台层数再刷新计时）
