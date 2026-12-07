"""苍白之火：描述校验、二件套物理伤害、四件套战技命中叠层（在场、0.3 秒间隔、满层二件套翻倍、7 秒整体到期）。"""
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, artifacts_from_stats, calculate_action, load_character,
                          simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.artifacts.paleflame.definition import MECHANISMS
from gi_simulator.equipment.artifacts.paleflame.mechanics import ICD_KEY, STACK_KEY, expire_in_place
from gi_simulator.equipment.artifacts.paleflame.validation import validate_record
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.eula import actions as eula

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
MAIN = dict(sands='attack_percent', goblet='physical_damage_bonus', circlet='crit_damage')
EULA = 10000051
SOURCE = 'artifact:paleflame'


def build(pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={'paleflame': pieces} if pieces else {})


def request(pieces=4, *, active=0):
    return ActionRequest(action=eula.cast_normal_attack(1), active_index=active, party=[
        PartyMember(character=load_character('eula'), artifacts=build(pieces)),
        PartyMember(character=load_character('zhongli'))])


def step(r, action, **update):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, **update})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.equipment_states.get(EULA, EquipmentState()).effect(SOURCE)


def expire(r, key):
    r = r.model_copy(deep=True)
    expire_in_place(r.equipment_states[EULA].effect(SOURCE), key)
    return r


def stack_buff(r):
    found = [b for b in collect_member_buffs(r, 0) if b.name.startswith('苍白之火×')]
    if not found:
        return 0, 0
    (b,) = found
    return b.attack_percent, b.elemental_damage_bonus.get(Element.NONE, 0)


def physical(r):
    return sum(b.elemental_damage_bonus.get(Element.NONE, 0) for b in collect_member_buffs(r, 0)
               if b.name.startswith('苍白之火'))


def test_registration_record_and_mechanisms():
    assert equipment_registration(SOURCE).identity == 15018
    validate_record(read_json('ChineseSimplified/artifacts/paleflame.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '造成的物理伤害提高25%。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('pieces,bonus', [(0, 0), (1, 0), (2, .25), (4, .25)])
def test_two_piece_physical_bonus(pieces, bonus):
    assert physical(request(pieces)) == pytest.approx(bonus)


def test_skill_hits_stack_with_interval_and_double_two_piece_at_max():
    r, first = step(request(), eula.cast_skill())
    # 命中后才获得：本次命中不受益。
    assert not any(u.name.startswith('苍白之火×') for u in first.damages[0].buff_usages)
    assert state(r).stacks == 1 and not state(r).ready
    assert stack_buff(r) == pytest.approx((.09, 0))
    r, _ = step(r, eula.cast_skill())
    assert state(r).stacks == 1  # 0.3 秒内不再叠层
    r, _ = step(expire(r, ICD_KEY), eula.cast_skill())
    assert state(r).stacks == 2
    assert stack_buff(r) == pytest.approx((.18, .25))
    assert physical(r) == pytest.approx(.5)  # 二件套效果提升 100%
    r, _ = step(expire(r, ICD_KEY), eula.cast_skill())
    assert state(r).stacks == 2  # 至多 2 层
    r = expire(r, STACK_KEY)
    assert stack_buff(r) == (0, 0) and physical(r) == pytest.approx(.25)


@pytest.mark.parametrize('action', [eula.cast_normal_attack(1), eula.cast_charged_attack(), eula.cast_burst()])
def test_other_attacks_do_not_stack(action):
    r, _ = step(request(), action)
    assert state(r).stacks == 0


def test_needs_four_pieces_and_holder_on_field():
    r, _ = step(request(2), eula.cast_skill())
    assert state(r).stacks == 0
    r, _ = step(request(active=1), eula.cast_skill(), active_index=1)
    assert state(r).stacks == 0


def battle(steps):
    party = [PartyMember(character=load_character('eula'), artifacts=build(4)),
             PartyMember(character=load_character('zhongli'))]
    result = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))
    assert result.completed, result.error
    return [(e.frame, e.details['skill'], [u['name'] for u in e.details['buff_usages'] if u['name'].startswith('苍白之火×')])
            for e in result.logs if e.kind == 'damage' and e.actor == EULA]


def test_battle_stacks_reach_two_and_expire_together():
    hits = battle([ActionCommand(action='skill'), Wait(frames=250), ActionCommand(action='skill_hold'),
                   ActionCommand(action='normal'), Wait(frames=450), ActionCommand(action='normal')])
    normals = [names for _, skill, names in hits if '普通攻击' in skill or '一段' in skill]
    assert normals[0] == ['苍白之火×2']
    assert normals[-1] == []  # 最后一次叠层 7 秒后整体清除
    hold = [names for _, skill, names in hits if '长按' in skill]
    assert hold == [['苍白之火×1']]  # 长按命中时已有点按的一层，叠层在命中之后
