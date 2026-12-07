"""尘世之锁（共享「金璋皇极」）：精炼参数、护盾强效、在场命中叠层、护盾庇护翻倍与到期。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.golden_majesty import expire_golden_majesty
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.klee import actions as klee

KLEE = 10000029
SOURCE = 'weapon:memoryofdust'


def request(refinement=1, *, shielded=False):
    return ActionRequest(action=klee.cast_normal_attack(1), shielded=shielded, party=[
        PartyMember(character=load_character('klee'), weapon=load_weapon('memoryofdust', refinement=refinement)),
        PartyMember(character=load_character('zhongli'))])


def step(r, action, active=0):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': active})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.equipment_states.get(KLEE, EquipmentState()).effect(SOURCE)


def ready(r):
    return expire_golden_majesty(r, 'klee', 'memoryofdust', 'icd')


def stack_attack(r):
    return sum(b.attack_percent for b in resolve_member_snapshot(r, 0).buffs if b.name.startswith('尘世之锁·'))


def usages(result):
    return [u.name for d in result.damages for u in d.buff_usages if u.name.startswith('尘世之锁·')]


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 14504
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_tiers_and_stacks(refinement):
    shield, per = (15 + 5 * refinement) / 100, (3 + refinement) / 100
    r = request(refinement)
    buffs = resolve_member_snapshot(r, 0).buffs
    assert sum(b.shield_strength for b in buffs if b.name == '尘世之锁') == pytest.approx(shield)
    r, first = step(r, klee.cast_normal_attack(1))
    assert state(r).stacks == 1 and not state(r).ready and usages(first) == []
    assert stack_attack(r) == pytest.approx(per)
    r, _ = step(r, klee.cast_normal_attack(2))
    assert state(r).stacks == 1
    for _ in range(6):
        r, _ = step(ready(r), klee.cast_normal_attack(1))
    assert state(r).stacks == 5 and stack_attack(r) == pytest.approx(5 * per)
    r = expire_golden_majesty(r, 'klee', 'memoryofdust', 'stacks')
    assert state(r).stacks == 0 and stack_attack(r) == 0


def test_shielded_doubles_attack_on_field_only():
    r, _ = step(request(5), klee.cast_normal_attack(1))
    _, plain = step(r, klee.cast_normal_attack(2))
    shielded = r.model_copy(update={'shielded': True})
    _, doubled = step(shielded, klee.cast_normal_attack(2))
    assert '尘世之锁·金璋皇极·护盾庇护' in usages(doubled) and '尘世之锁·金璋皇极·护盾庇护' not in usages(plain)
    extra = next(u for d in doubled.damages for u in d.buff_usages if u.name.endswith('护盾庇护'))
    assert extra.values['attack_percent'] == pytest.approx(.08)
    _, off = step(shielded, klee.cast_normal_attack(2), active=1)
    assert '尘世之锁·金璋皇极·护盾庇护' not in usages(off)


def test_battle_shield_system_integration():
    def run_battle(with_shield):
        party = [
            PartyMember(character=load_character('klee'), weapon=load_weapon('memoryofdust', refinement=1)),
            PartyMember(character=load_character('zhongli')),
        ]
        steps = ([Swap(actor='zhongli'), ActionCommand(action='skill_hold'), Swap(actor='klee')] if with_shield else []) + [
            ActionCommand(action='normal'), ActionCommand(action='normal'), ActionCommand(action='normal'),
            Wait(frames=120),
        ]
        return simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))

    no_shield = run_battle(False)
    with_shield = run_battle(True)
    assert no_shield.completed and with_shield.completed
    assert any(
        b['name'] == '尘世之锁·金璋皇极·护盾庇护'
        for e in with_shield.logs if e.kind == 'damage' and e.actor == KLEE
        for b in e.details.get('buff_usages', [])
    )
    assert not any(
        b['name'] == '尘世之锁·金璋皇极·护盾庇护'
        for e in no_shield.logs if e.kind == 'damage' and e.actor == KLEE
        for b in e.details.get('buff_usages', [])
    )
