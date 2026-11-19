"""息灾：精炼参数、常驻元素增伤、圆顿窗口、叠层、后台翻倍与按帧战斗。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.calamity_queller.definition import MECHANISMS
from gi_simulator.equipment.weapons.calamity_queller.mechanics import advance_calamity, expire_calamity
from gi_simulator.equipment.weapons.calamity_queller.models import CalamityQuellerState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.shenhe import actions as shenhe

SHENHE = 10000063
SOURCE = 'weapon:calamityqueller'


def request(refinement=1):
    return ActionRequest(action=shenhe.cast_skill(), party=[
        PartyMember(character=load_character('shenhe'), weapon=load_weapon('calamityqueller', refinement=refinement)),
        PartyMember(character=load_character('kaeya'))])


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def weapon_buffs(r, index=0):
    return {b.name: b for b in collect_member_buffs(r, index) if b.name.startswith('息灾')}


def state(r):
    return r.equipment_states.get(SHENHE, EquipmentState()).effect(SOURCE)


def test_registration_metadata_and_mechanisms():
    registration = equipment_registration('weapon:calamityqueller')
    assert registration.key == 'calamityqueller' and registration.identity == 13507
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])
    with pytest.raises(ValueError):
        ActionRequest(action=shenhe.cast_skill(), party=[
            PartyMember(character=load_character('kaeya'), weapon=load_weapon('calamityqueller'))])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_refinement_parameters_and_static_bonus(refinement):
    r = request(refinement)
    buffs = weapon_buffs(r)
    assert buffs['息灾'].all_elemental_damage_bonus == pytest.approx((12 + 3 * (refinement - 1)) / 100)
    assert '息灾·圆顿' not in buffs
    r, _ = step(r, shenhe.cast_skill())
    r = advance_calamity(r, 'shenhe', 6)
    assert weapon_buffs(r)['息灾·圆顿'].attack_percent == pytest.approx(6 * (3.2 + .8 * (refinement - 1)) / 100)


def test_skill_cast_activates_and_refresh_keeps_stacks():
    r, result = step(request(), shenhe.cast_skill())
    assert state(r).active and state(r).stacks == 0
    assert ('calamity.consummation', 20) in {(e.key, e.duration) for e in result.state_events}
    assert weapon_buffs(r)['息灾·圆顿'].attack_percent == 0
    r = advance_calamity(r, 'shenhe', 3)
    assert state(r).stacks == 3
    r, _ = step(r, shenhe.cast_skill_hold())
    assert state(r).active and state(r).stacks == 3
    assert state(advance_calamity(r, 'shenhe', 10)).stacks == 6


def test_burst_and_followups_do_not_activate():
    r, _ = step(request(), shenhe.cast_burst())
    assert not state(r).active
    assert state(advance_calamity(r, 'shenhe', 5)).stacks == 0


def test_off_field_doubles_attack():
    r, _ = step(request(), shenhe.cast_skill())
    r = advance_calamity(r, 'shenhe', 2)
    on = weapon_buffs(r)['息灾·圆顿'].attack_percent
    r.active_index = 1
    off = weapon_buffs(r)['息灾·圆顿'].attack_percent
    assert on == pytest.approx(.064) and off == pytest.approx(2 * on)


def test_expiry_and_state_validation():
    r, _ = step(request(), shenhe.cast_skill())
    r = advance_calamity(r, 'shenhe', 4)
    expired = expire_calamity(r, 'shenhe')
    assert not state(expired).active and state(expired).stacks == 0 and state(r).stacks == 4
    with pytest.raises(ValueError):
        CalamityQuellerState(stacks=2)
    with pytest.raises(ValueError):
        advance_calamity(r, 'kaeya', 1)
    with pytest.raises(ValueError):
        advance_calamity(r, 'shenhe', -1)


def test_state_isolated_per_holder():
    r = ActionRequest(action=shenhe.cast_skill(), party=[
        PartyMember(character=load_character('shenhe'), weapon=load_weapon('calamityqueller')),
        PartyMember(character=load_character('escoffier'), weapon=load_weapon('calamityqueller'))])
    r, _ = step(r, shenhe.cast_skill())
    assert r.equipment_states[SHENHE].effect(SOURCE).active
    escoffier = r.equipment_states.get(10000112, EquipmentState()).effect(SOURCE)
    assert not escoffier.active


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(steps):
    r = BattleRequest(party=[PartyMember(character=load_character('shenhe'), weapon=load_weapon('calamityqueller')),
                             PartyMember(character=load_character('xingqiu'))],
                      rotations=[Rotation(steps=steps)], log_mode='full')
    return simulate_battle(r)


def final(out):
    return out.final_state['equipment'][str(SHENHE)]['effects'][SOURCE]


@pytest.mark.parametrize('wait,active,stacks', [(30, True, 1), (150, True, 3), (500, True, 6), (1300, False, 0)])
def test_battle_stacks_each_second_and_expire(wait, active, stacks):
    out = battle([ActionCommand(action='skill'), Wait(frames=wait)])
    assert out.completed, out.error
    # 施放帧（第 0 帧）获得圆顿：每 60 帧一层，第 1200 帧到期；战斗在 38 + wait 帧结束。
    assert final(out) == {'active': active, 'stacks': stacks}


def test_battle_refresh_keeps_stacks_and_extends():
    out = battle([ActionCommand(action='skill'), Wait(frames=650), ActionCommand(action='skill'), Wait(frames=900)])
    assert out.completed, out.error
    assert final(out) == {'active': True, 'stacks': 6}
    expiry = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'calamity.consummation']
    assert expiry == []
