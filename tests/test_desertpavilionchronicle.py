"""沙上楼阁史话：描述校验、二件套风伤、四件套重击命中后 15 秒普攻 / 重击 / 下落增伤与普攻攻速（按帧战斗只加速普攻接普攻）。"""
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, artifacts_from_stats, calculate_action, load_character,
                          simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.artifacts.desertpavilionchronicle.definition import MECHANISMS, WINDOW_KEY
from gi_simulator.equipment.artifacts.desertpavilionchronicle.mechanics import expire_in_place
from gi_simulator.equipment.artifacts.desertpavilionchronicle.validation import validate_record
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.keqing import actions as keqing

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
MAIN = dict(sands='attack_percent', goblet='electro_damage_bonus', circlet='crit_damage')
KEQING = 10000042
SOURCE = 'artifact:desertpavilionchronicle'
NAME = '沙上楼阁史话'


def build(pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={'desertpavilionchronicle': pieces} if pieces else {})


def request(pieces=4):
    return ActionRequest(action=keqing.cast_charged_attack(), active_index=0, caster_index=0, party=[
        PartyMember(character=load_character('keqing'), artifacts=build(pieces)),
        PartyMember(character=load_character('zhongli'))])


def step(r, action):
    r = r.model_copy(deep=True, update={'action': action})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def used(result):
    return any(u.name == NAME for d in result.damages for u in d.buff_usages)


def test_registration_record_and_mechanisms():
    assert equipment_registration(SOURCE).identity == 15027
    validate_record(read_json('ChineseSimplified/artifacts/desertpavilionchronicle.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '获得15%风元素伤害加成。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('pieces,bonus', [(0, 0), (1, 0), (2, .15), (4, .15)])
def test_two_piece_anemo(pieces, bonus):
    found = [b.elemental_damage_bonus.get(Element.ANEMO, 0) for b in collect_member_buffs(request(pieces), 0)
             if b.name == '沙上楼阁史话·2件套']
    assert sum(found) == pytest.approx(bonus)


def test_charged_hit_opens_window_for_normal_charged_plunge():
    r, first = step(request(), keqing.cast_charged_attack())
    # 命中后生效：重击第一段不受益，同一重击的第二段已受益。
    assert [any(u.name == NAME for u in d.buff_usages) for d in first.damages] == [False, True]
    assert r.equipment_states[KEQING].effect(SOURCE).active
    for action in (keqing.cast_normal_attack(1), keqing.cast_charged_attack(), keqing.cast_low_plunge()):
        _, hit = step(r, action)
        assert used(hit)
        assert all(u.values['damage_bonus'] == pytest.approx(.4) for d in hit.damages for u in d.buff_usages
                   if u.name == NAME)
    for action in (keqing.cast_skill(), keqing.cast_burst()):
        _, hit = step(r, action)
        assert not used(hit)
    r = r.model_copy(deep=True)
    expire_in_place(r.equipment_states[KEQING].effect(SOURCE), WINDOW_KEY)
    _, after = step(r, keqing.cast_normal_attack(1))
    assert not used(after)


def test_other_hits_and_two_pieces_do_not_open():
    for action in (keqing.cast_normal_attack(1), keqing.cast_skill()):
        r, _ = step(request(), action)
        assert not r.equipment_states.get(KEQING, EquipmentState()).effect(SOURCE).active
    r, _ = step(request(2), keqing.cast_charged_attack())
    assert not r.equipment_states.get(KEQING, EquipmentState()).effect(SOURCE).active


def starts(pieces, steps):
    party = [PartyMember(character=load_character('keqing'), artifacts=build(pieces)),
             PartyMember(character=load_character('zhongli'))]
    result = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))
    assert result.completed, result.error
    return [e.frame for e in result.logs if e.kind == 'action_start' and e.actor == KEQING]


def test_battle_attack_speed_only_for_normals_after_normals():
    steps = [ActionCommand(action='charged_attack'), ActionCommand(action='normal'), ActionCommand(action='normal'),
             ActionCommand(action='normal'), Wait(frames=30)]
    fast, slow = starts(4, steps), starts(2, steps)
    assert fast[:3] == slow[:3]  # 重击本身与接在重击后的第一段普攻不加速
    assert fast[3] < slow[3]  # 普攻接普攻加速
    assert fast[3] - fast[2] < slow[3] - slow[2]
