"""辰砂往生录：描述校验、二件套攻击力、四件套潜光（施放爆发开启、生命值降低叠层、0.8 秒间隔、退场移除、再次爆发重置）。"""
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, apply_health_changes, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, artifacts_from_stats, calculate_action, load_character,
                          simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import collect_member_buffs, resolve_member_stats
from gi_simulator.models.health import HealthChange, HealthState
from gi_simulator.equipment.artifacts.vermillionhereafter.definition import MECHANISMS, ICD_KEY, WINDOW_KEY
from gi_simulator.equipment.artifacts.vermillionhereafter.mechanics import expire_in_place
from gi_simulator.equipment.artifacts.vermillionhereafter.validation import validate_record
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.keqing import actions as keqing

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
MAIN = dict(sands='attack_percent', goblet='electro_damage_bonus', circlet='crit_damage')
KEQING, XIAO = 10000042, 10000026
SOURCE = 'artifact:vermillionhereafter'


def build(pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={'vermillionhereafter': pieces} if pieces else {})


def request(pieces=4, *, active=0):
    r = ActionRequest(action=keqing.cast_burst(), active_index=active, caster_index=0, party=[
        PartyMember(character=load_character('keqing'), artifacts=build(pieces)),
        PartyMember(character=load_character('zhongli'))])
    for i, m in enumerate(r.party):
        hp = resolve_member_stats(r, i)['hp']
        r.health_states[m.character.id] = HealthState(current=hp, maximum=hp)
    return r


def step(r, action, **update):
    r = r.model_copy(deep=True, update={'action': action, **update})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.equipment_states.get(KEQING, EquipmentState()).effect(SOURCE)


def lose_hp(r, target=KEQING, reason='damage'):
    r, _, _ = apply_health_changes(r, [HealthChange(target_id=target, source_id=target, amount=-100, reason=reason)])
    return r


def expire(r, key):
    r = r.model_copy(deep=True)
    expire_in_place(state(r), key)
    return r


def light(r):
    return sum(b.attack_percent for b in collect_member_buffs(r, 0) if '潜光' in b.name)


def test_registration_record_and_mechanisms():
    assert equipment_registration(SOURCE).identity == 15023
    validate_record(read_json('ChineseSimplified/artifacts/vermillionhereafter.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '攻击力提高18%。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('pieces,bonus', [(0, 0), (1, 0), (2, .18), (4, .18)])
def test_two_piece_attack(pieces, bonus):
    found = [b.attack_percent for b in collect_member_buffs(request(pieces), 0) if b.name == '辰砂往生录·2件套']
    assert sum(found) == pytest.approx(bonus)


def test_burst_opens_light_and_hp_loss_stacks_with_interval():
    r, _ = step(request(), keqing.cast_burst())
    assert state(r).active and light(r) == pytest.approx(.08)
    r = lose_hp(r)
    assert state(r).stacks == 1 and light(r) == pytest.approx(.18)
    r = lose_hp(r, reason='drain')
    assert state(r).stacks == 1  # 0.8 秒内只叠一次
    for expected in (2, 3, 4, 4):
        r = lose_hp(expire(r, ICD_KEY), reason='drain')
        assert state(r).stacks == expected
    assert light(r) == pytest.approx(.48)
    # 再次施放爆发：移除原有潜光，从 8% 重新开始。
    r, _ = step(r, keqing.cast_burst())
    assert state(r).stacks == 0 and light(r) == pytest.approx(.08)
    r = expire(r, WINDOW_KEY)
    assert light(r) == 0


def test_hp_loss_without_light_or_four_pieces_does_nothing():
    assert state(lose_hp(request())).stacks == 0
    r, _ = step(request(), keqing.cast_burst())
    assert state(lose_hp(r, target=10000030)).stacks == 0  # 其他角色的生命值降低不计（gcsim 计入）
    r, _ = step(request(2), keqing.cast_burst())
    assert not state(r).active
    r, _ = step(request(active=1), keqing.cast_burst())
    assert not state(r).active  # 装备者不在场


def test_leaving_field_removes_light():
    r, _ = step(request(), keqing.cast_burst())
    r = lose_hp(r)
    from gi_simulator import switch_active_member
    r, _ = switch_active_member(r, 1)
    assert not state(r).active and state(r).stacks == 0 and light(r) == 0


def battle(steps):
    party = [PartyMember(character=load_character('xiao'), artifacts=build(4)),
             PartyMember(character=load_character('zhongli'))]
    result = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))
    assert result.completed, result.error
    return result


def test_battle_xiao_burst_drain_stacks_and_swap_clears():
    result = battle([ActionCommand(action='burst')] + [ActionCommand(action='high_plunge')] * 6
                    + [Swap(actor='zhongli'), Swap(actor='xiao'), ActionCommand(action='high_plunge')])
    names = [next((u['name'] for u in e.details['buff_usages'] if '潜光' in u['name']), None)
             for e in result.logs if e.kind == 'damage' and e.actor == XIAO]
    stacks = [int(n.rsplit('×', 1)[1]) for n in names if n]
    assert stacks == sorted(stacks) and stacks[0] <= 1 and max(stacks) == 4
    assert names[-1] is None  # 退场后潜光消失
