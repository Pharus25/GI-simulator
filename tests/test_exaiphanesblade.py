"""星锋剑：精炼参数（r1 与 r2～r5 的不同格式）、只对旅行者生效、元素共鸣暴伤（精炼 2 起）、命中后攻击力与回能（5 秒冷却）。"""
import pytest
from enka.enums.gi import Element

from gi_simulator import ActionRequest, PartyMember, apply_action_result, calculate_action, load_character, load_weapon
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.exaiphanes_blade.mechanics import expire_exaiphanes
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models import Skill

AETHER = 10000005
SOURCE = 'weapon:exaiphanesblade'
HIT = Skill(name='测试攻击', multiplier=100, element=Element.NONE, damage_type='normal')


def request(holder='aether', refinement=1, active=0):
    return ActionRequest(action=HIT, active_index=active, party=[
        PartyMember(character=load_character(holder), weapon=load_weapon('exaiphanesblade', refinement=refinement)),
        PartyMember(character=load_character('xingqiu'))])


def step(r, caster=0):
    r = r.model_copy(deep=True, update={'action': HIT, 'caster_index': caster})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def buffs(r):
    return [b for b in resolve_member_snapshot(r, 0).buffs if b.name.startswith('星锋剑·')]


def state(r, identity=AETHER):
    return r.equipment_states.get(identity, EquipmentState()).effect(SOURCE)


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 11521
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement,attack,energy,crit', [
    (1, .16, 3, 0), (2, .20, 3, .42), (3, .24, 5, .42), (4, .32, 5, .42), (5, .40, 5, .42)])
def test_traveler_tiers(refinement, attack, energy, crit):
    r = request(refinement=refinement)
    assert sum(b.crit_damage for b in buffs(r)) == pytest.approx(crit)
    r, result = step(r)
    assert state(r).window and not state(r).ready
    assert [e.amount for e in result.energy_events if e.reason == '星锋剑'] == [energy]
    assert sum(b.attack_percent for b in buffs(r)) == pytest.approx(attack)
    # 冷却中命中不再触发。
    r, again = step(r)
    assert not [e for e in again.energy_events if e.reason == '星锋剑']
    r = expire_exaiphanes(r, 'aether', 'window')
    assert sum(b.attack_percent for b in buffs(r)) == 0
    r = expire_exaiphanes(r, 'aether', 'cooldown')
    assert state(r).ready


def test_background_traveler_triggers():
    r, _ = step(request(active=1))
    assert state(r).window


def test_non_traveler_has_no_passive():
    r = request('keqing', refinement=5)
    assert buffs(r) == []
    r, result = step(r)
    assert not state(r, 10000042).window and not result.energy_events


def test_missed_hit_does_not_trigger():
    r, _ = step(request().model_copy(update={'hit': False}))
    assert not state(r).window
