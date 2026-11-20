"""星鹫赤羽：精炼参数、扩散后攻击力、按异元素人数的重击与爆发增伤、到期与按帧战斗。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, ReactionEvent, Rotation, Swap,
                          Wait, apply_action_result, calculate_action, load_character, load_weapon,
                          record_combat_events, simulate_battle)
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.astral_vultures_crimson_plumage.definition import MECHANISMS
from gi_simulator.equipment.weapons.astral_vultures_crimson_plumage.mechanics import expire_astral_vulture
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.yelan import actions as yelan

YELAN = 10000060
SOURCE = 'weapon:astralvulturescrimsonplumage'


def request(refinement=1, team=('xingqiu',), active=0):
    return ActionRequest(action=yelan.cast_burst(), active_index=active, party=[
        PartyMember(character=load_character('yelan'), weapon=load_weapon(KEY, refinement=refinement)),
        *(PartyMember(character=load_character(k)) for k in team)])


KEY = 'astralvulturescrimsonplumage'


def swirl(r, source='yelan', reaction='swirl', elements=('anemo', 'hydro')):
    result = record_combat_events(r, [ReactionEvent(source_id=source, reaction=reaction, elements=list(elements))])
    return apply_action_result(r, result)


def state(r):
    return r.equipment_states.get(YELAN, EquipmentState()).effect(SOURCE)


def bonus(r, action):
    r = r.model_copy(deep=True, update={'action': action})
    return calculate_action(r).damages[0].breakdown.damage_bonus_multiplier


def test_registration_and_mechanisms():
    assert equipment_registration(SOURCE).identity == 15514
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_refinement_parameters(refinement):
    r = swirl(request(refinement))
    attack = next(b for b in collect_member_buffs(r, 0) if b.name.endswith('·攻击力'))
    assert attack.attack_percent == pytest.approx((18 + 6 * refinement) / 100)
    base = bonus(request(refinement, ('xingqiu',)), yelan.cast_burst())
    one = bonus(request(refinement, ('kaedeharakazuha',)), yelan.cast_burst())
    two = bonus(request(refinement, ('kaedeharakazuha', 'shenhe')), yelan.cast_burst())
    assert one - base == pytest.approx((7.5 + 2.5 * refinement) / 100)
    assert two - base == pytest.approx((7.5 + 2.5 * refinement) * 2.4 / 100)


def test_charged_bonus_doubles_burst_value():
    base = bonus(request(1, ('xingqiu',)), yelan.cast_charged_attack())
    two = bonus(request(1, ('kaedeharakazuha', 'shenhe')), yelan.cast_charged_attack())
    assert two - base == pytest.approx(.48)
    assert bonus(request(1, ('kaedeharakazuha',)), yelan.cast_skill()) == bonus(request(1, ('xingqiu',)), yelan.cast_skill())


def test_only_own_on_field_swirls():
    assert not state(swirl(request(), source='xingqiu')).attack_active
    assert not state(swirl(request(active=1))).attack_active
    assert state(swirl(request(), reaction='stellar_swirl', elements=('anemo', 'cryo'))).attack_active
    assert not state(swirl(request(), reaction='freeze', elements=('hydro', 'cryo'))).attack_active
    assert not state(expire_astral_vulture(swirl(request()), 'yelan')).attack_active


def test_battle_attack_expires():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('yelan'), weapon=load_weapon(KEY)),
               PartyMember(character=load_character('kaedeharakazuha'))],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=30)])], log_mode='full'))
    assert out.completed, out.error
    assert not out.final_state['equipment'][str(YELAN)]['effects'].get(SOURCE, {}).get('attack_active')
    burst = [e for e in out.logs if e.kind == 'damage' and e.details['action'] == 'skill']
    assert burst and any(u['name'].endswith('元素爆发增伤') for e in burst for u in e.details['buff_usages']) is False
