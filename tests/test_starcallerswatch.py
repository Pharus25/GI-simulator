"""祭星者之望：精炼参数、元素精通、护盾事件触发照夜之镜、限频、当前场上角色增伤与按帧战斗。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, ShieldEvent, Swap, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, record_combat_events,
                          simulate_battle)
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.starcallers_watch.definition import MECHANISMS
from gi_simulator.equipment.weapons.starcallers_watch.mechanics import expire_starcaller
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.citlali import actions as citlali

CITLALI = 10000107
SOURCE = 'weapon:starcallerswatch'


def request(refinement=1, holder='citlali'):
    return ActionRequest(action=citlali.cast_skill(), party=[
        PartyMember(character=load_character(holder), weapon=load_weapon('starcallerswatch', refinement=refinement)),
        PartyMember(character=load_character('xingqiu'))])


def mirror(r, index):
    return [b for b in collect_member_buffs(r, index) if b.name.endswith('照夜之镜')]


def state(r, owner=CITLALI):
    return r.equipment_states.get(owner, EquipmentState()).effect(SOURCE)


def shield(r, source='citlali'):
    result = record_combat_events(r, [ShieldEvent(source_id=source)])
    return apply_action_result(r, result), result


def test_registration_and_mechanisms():
    registration = equipment_registration('weapon:starcallerswatch')
    assert registration.identity == 14517
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_refinement_parameters(refinement):
    r = request(refinement)
    mastery = next(b for b in collect_member_buffs(r, 0) if b.name == '祭星者之望')
    assert mastery.elemental_mastery == 75 + 25 * refinement
    r, _ = shield(r)
    assert mirror(r, 0)[0].damage_bonus == pytest.approx((21 + 7 * refinement) / 100)


def test_mirror_only_for_active_member_and_follows_switch():
    r, result = shield(request())
    assert {(e.key, e.duration) for e in result.state_events} == {('starcaller.mirror', 15), ('starcaller.icd', 14)}
    assert mirror(r, 0) and not mirror(r, 1)
    r.active_index = 1
    assert mirror(r, 1) and not mirror(r, 0)


def test_mirror_requires_own_shield_and_respects_interval():
    r, _ = shield(request(), source='xingqiu')
    assert not state(r).mirror_active
    r, _ = shield(r)
    r = expire_starcaller(r, 'citlali', 'mirror')
    assert not state(r).mirror_active and not state(r).ready
    r, again = shield(r)
    assert not state(r).mirror_active and not again.state_events
    r, _ = shield(expire_starcaller(r, 'citlali', 'icd'))
    assert state(r).mirror_active


def test_citlali_skill_emits_shield_event_and_triggers_mirror():
    r = request()
    result = calculate_action(r)
    r = apply_action_result(r, result)
    assert state(r).mirror_active
    # 本次战技伤害在护盾事件之前结算，不享受新获得的照夜之镜。
    assert not any(u.name.endswith('照夜之镜') for u in result.damages[0].buff_usages or [])
    r = r.model_copy(update={'action': citlali.cast_normal_attack(1)})
    hit = calculate_action(r)
    assert any(u.name.endswith('照夜之镜') for u in hit.damages[0].buff_usages or [])


def test_expiry_requires_holder():
    with pytest.raises(ValueError):
        expire_starcaller(request(), 'xingqiu', 'mirror')
    with pytest.raises(ValueError):
        expire_starcaller(request(), 'citlali', 'other')


def battle(steps):
    r = BattleRequest(party=[PartyMember(character=load_character('citlali'), weapon=load_weapon('starcallerswatch')),
                             PartyMember(character=load_character('xingqiu'))],
                      rotations=[Rotation(steps=steps)], log_mode='full')
    return simulate_battle(r)


def test_battle_mirror_window_and_interval():
    out = battle([ActionCommand(action='skill'), Swap(actor='xingqiu'), ActionCommand(action='normal'),
                  Wait(frames=1000), Swap(actor='citlali'), ActionCommand(action='skill'), Wait(frames=60)])
    assert out.completed, out.error
    events = [e for e in out.logs if e.kind == 'reaction_event' and e.details['event']['kind'] == 'shield']
    assert len(events) == 2
    first, second = events[0].frame, events[1].frame
    expiry = {e.details['key']: e.frame for e in out.logs if e.kind == 'state_expire'
              and e.details['key'].startswith('starcaller.')}
    assert expiry['starcaller.mirror'] == first + 900 and expiry['starcaller.icd'] == first + 840
    # 第二次战技在限频结束后施放，再次获得照夜之镜。
    assert second > first + 840 and out.final_state['equipment'][str(CITLALI)]['effects'][SOURCE]['mirror_active']
    usages = [u for e in out.logs if e.kind == 'damage' and e.actor == 10000025
              for u in e.details.get('buff_usages', []) if u['name'].endswith('照夜之镜')]
    assert usages, 'active Xingqiu receives the Mirror of Night bonus'
