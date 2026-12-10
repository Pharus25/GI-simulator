"""鹤鸣余音：精炼参数、全队下落增伤、全队下落命中回能、冷却与到期。"""
import pytest

from gi_simulator import ActionRequest, PartyMember, apply_action_result, calculate_action, load_character, load_weapon
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.weapons.cranes_echoing_call.mechanics import expire_cranes_echoing_call
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models import HitContext
from gi_simulator.skills.xianyun import actions as xianyun
from gi_simulator.skills.xiao import actions as xiao

SOURCE = 'weapon:cranesechoingcall'
XIANYUN_ID = 10000093
XIAO_ID = 10000026


def make_request(refinement=1, *, caster_index=0, active_index=0, action=None, hit=True):
    party = [
        PartyMember(
            character=load_character('xianyun'),
            weapon=load_weapon('cranesechoingcall', refinement=refinement),
        ),
        PartyMember(character=load_character('xiao')),
    ]
    return ActionRequest(
        action=action or xianyun.cast_high_plunge(level=1),
        party=party,
        caster_index=caster_index,
        active_index=active_index,
        hit_contexts=[HitContext(hit=hit)],
    )


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 14515
    assert registration.metadata.name == '鹤鸣余音'
    mechanisms = resolve(registration.mechanisms_loader)
    assert mechanisms[0].get('snapshot') == 'live'
    for mechanism in mechanisms:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_plunge_buff_energy_restore_icd_and_expiry(refinement):
    expected_bonus = (15 + 13 * refinement) / 100
    expected_energy = 2.25 + 0.25 * refinement

    # 初始未触发全队增伤
    r0 = make_request(refinement)
    for idx in (0, 1):
        buffs = resolve_member_snapshot(r0, idx, damage_type='plunge').buffs
        assert not any('鹤鸣余音' in b.name for b in buffs)

    # 装备者下落命中：触发全队 20s 增伤（本次命中不吃）并为装备者回能
    res1 = calculate_action(r0)
    assert not any(u.name.startswith('鹤鸣余音') for u in res1.damages[0].buff_usages)
    assert len(res1.energy_events) == 1
    assert res1.energy_events[0].target_id == XIANYUN_ID
    assert res1.energy_events[0].amount == pytest.approx(expected_energy)

    r1 = apply_action_result(r0, res1)
    state1 = r1.equipment_states[XIANYUN_ID].effect(SOURCE)
    assert state1.buff_active is True
    assert state1.energy_ready is False

    # 全队下落攻击均吃到增伤，普攻不吃
    for idx in (0, 1):
        plunge_buffs = resolve_member_snapshot(r1, idx, damage_type='plunge').buffs
        assert sum(b.damage_bonus for b in plunge_buffs if '鹤鸣余音' in b.name) == pytest.approx(expected_bonus)
        normal_buffs = resolve_member_snapshot(r1, idx, damage_type='normal').buffs
        assert not any('鹤鸣余音' in b.name for b in normal_buffs)

    # 队友在 0.7s 冷却内下落命中：吃到增伤，但不重复回能
    r2_req = r1.model_copy(update={'action': xiao.cast_high_plunge(level=1), 'caster_index': 1, 'active_index': 1})
    res2 = calculate_action(r2_req)
    assert any(u.name.startswith('鹤鸣余音') for u in res2.damages[0].buff_usages)
    assert res2.energy_events == []

    # 冷却结束后，队友下落命中（装备者在后台）：为装备者回能
    r2_ready = expire_cranes_echoing_call(apply_action_result(r2_req, res2), XIANYUN_ID, 'energy_icd')
    assert r2_ready.equipment_states[XIANYUN_ID].effect(SOURCE).energy_ready is True
    res3 = calculate_action(r2_ready)
    assert len(res3.energy_events) == 1
    assert res3.energy_events[0].target_id == XIANYUN_ID
    assert res3.energy_events[0].amount == pytest.approx(expected_energy)

    # 20s 增伤到期后移除全队增伤
    r_expired = expire_cranes_echoing_call(apply_action_result(r2_ready, res3), XIANYUN_ID, 'plunge_buff')
    assert r_expired.equipment_states[XIANYUN_ID].effect(SOURCE).buff_active is False
    for idx in (0, 1):
        assert not any('鹤鸣余音' in b.name for b in resolve_member_snapshot(r_expired, idx, damage_type='plunge').buffs)


def test_teammate_plunge_does_not_grant_buff_and_miss_or_normal_ignored():
    # 未命中不触发
    r_miss = make_request(1, hit=False)
    res_miss = calculate_action(r_miss)
    assert res_miss.energy_events == []
    assert apply_action_result(r_miss, res_miss).equipment_states.get(XIANYUN_ID, EquipmentState()).effect(SOURCE).buff_active is False

    # 战技命中不触发
    r_skill = make_request(1, action=xianyun.cast_skill(level=1))
    res_skill = calculate_action(r_skill)
    assert res_skill.energy_events == []
    assert apply_action_result(r_skill, res_skill).equipment_states.get(XIANYUN_ID, EquipmentState()).effect(SOURCE).buff_active is False

    # 队友下落命中仅回能，不开启全队增伤
    r_xiao = make_request(1, caster_index=1, active_index=1, action=xiao.cast_high_plunge(level=1))
    res_xiao = calculate_action(r_xiao)
    assert len(res_xiao.energy_events) == 1
    r_after = apply_action_result(r_xiao, res_xiao)
    assert r_after.equipment_states.get(XIANYUN_ID, EquipmentState()).effect(SOURCE).buff_active is False
