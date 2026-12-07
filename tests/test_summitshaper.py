"""斫峰之刃（共享「金璋皇极」）：精炼参数、护盾强效、在场命中叠层（0.3 秒一次、至多 5 层、共用 8 秒）、护盾庇护翻倍与到期。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.golden_majesty import expire_golden_majesty
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.keqing import actions as keqing

KEQING = 10000042
SOURCE = 'weapon:summitshaper'


def request(refinement=1, *, shielded=False):
    return ActionRequest(action=keqing.cast_normal_attack(1), shielded=shielded, party=[
        PartyMember(character=load_character('keqing'), weapon=load_weapon('summitshaper', refinement=refinement)),
        PartyMember(character=load_character('zhongli'))])


def step(r, action, active=0):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': active})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.equipment_states.get(KEQING, EquipmentState()).effect(SOURCE)


def ready(r):
    return expire_golden_majesty(r, 'keqing', 'summitshaper', 'icd')


def stack_attack(r):
    return sum(b.attack_percent for b in resolve_member_snapshot(r, 0).buffs if b.name.startswith('斫峰之刃·'))


def usages(result):
    return [u.name for d in result.damages for u in d.buff_usages if u.name.startswith('斫峰之刃·')]


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 11504
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_tiers_and_stacks(refinement):
    shield, per = (15 + 5 * refinement) / 100, (3 + refinement) / 100
    r = request(refinement)
    buffs = resolve_member_snapshot(r, 0).buffs
    assert sum(b.shield_strength for b in buffs if b.name == '斫峰之刃') == pytest.approx(shield)
    r, first = step(r, keqing.cast_normal_attack(1))
    # 命中后才叠层：本次命中不受益。
    assert state(r).stacks == 1 and not state(r).ready and usages(first) == []
    assert stack_attack(r) == pytest.approx(per)
    # 叠层间隔内的命中不叠层。
    r, _ = step(r, keqing.cast_normal_attack(2))
    assert state(r).stacks == 1
    for _ in range(6):
        r, _ = step(ready(r), keqing.cast_normal_attack(1))
    assert state(r).stacks == 5 and stack_attack(r) == pytest.approx(5 * per)
    r = expire_golden_majesty(r, 'keqing', 'summitshaper', 'stacks')
    assert state(r).stacks == 0 and stack_attack(r) == 0


def test_shielded_doubles_attack_on_field_only():
    r, _ = step(request(5), keqing.cast_normal_attack(1))
    _, plain = step(r, keqing.cast_normal_attack(2))
    shielded = r.model_copy(update={'shielded': True})
    _, doubled = step(shielded, keqing.cast_normal_attack(2))
    assert '斫峰之刃·金璋皇极·护盾庇护' in usages(doubled) and '斫峰之刃·金璋皇极·护盾庇护' not in usages(plain)
    extra = next(u for d in doubled.damages for u in d.buff_usages if u.name.endswith('护盾庇护'))
    assert extra.values['attack_percent'] == pytest.approx(.08)  # R5 一层 8%，翻倍部分再加 8%
    # 后台命中：护盾只保护场上角色，不翻倍，也不叠层。
    _, off = step(shielded, keqing.cast_normal_attack(2), active=1)
    assert '斫峰之刃·金璋皇极·护盾庇护' not in usages(off)
    off_r, _ = step(ready(r), keqing.cast_normal_attack(1), active=1)
    assert state(off_r).stacks == 1


def test_missed_hits_do_not_stack():
    r = request().model_copy(update={'hit': False})
    r, _ = step(r, keqing.cast_normal_attack(1))
    assert state(r).stacks == 0


def battle(shield):
    party = [PartyMember(character=load_character('keqing'), weapon=load_weapon('summitshaper')),
             PartyMember(character=load_character('zhongli'))]
    steps = ([Swap(actor='zhongli'), ActionCommand(action='skill_hold'), Swap(actor='keqing')] if shield else []) + [
        ActionCommand(action='normal'), ActionCommand(action='normal'), ActionCommand(action='normal'),
        Wait(frames=600)]
    return simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))


def test_battle_stacks_shield_and_expiry():
    on, off = battle(True), battle(False)
    assert on.completed, on.error
    assert off.completed, off.error
    refreshes = [e.frame for e in off.logs if e.kind == 'state' and e.details['key'] == 'summitshaper.stacks']
    icd = [e.frame for e in off.logs if e.kind == 'state' and e.details['key'] == 'summitshaper.icd']
    expiries = [e.frame for e in off.logs if e.kind == 'state_expire' and e.details['key'] == 'summitshaper.stacks']
    assert len(refreshes) >= 2 and all(b - a >= 18 for a, b in zip(icd, icd[1:]))
    assert expiries == [refreshes[-1] + 480]

    def shielded_hits(result):
        return [any(u['name'].endswith('护盾庇护') for u in e.details['buff_usages'])
                for e in result.logs if e.kind == 'damage' and e.actor == KEQING]
    assert any(shielded_hits(on)) and not any(shielded_hits(off))
