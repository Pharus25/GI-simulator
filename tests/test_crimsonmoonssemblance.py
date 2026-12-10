"""赤月之形：精炼参数、重击赋予生命之契、按生命之契增伤与按帧间隔。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.engine.health import initialize_health
from gi_simulator.equipment.weapons.crimson_moons_semblance.definition import MECHANISMS, SOURCE
from gi_simulator.equipment.weapons.crimson_moons_semblance.mechanics import expire_crimson_moon
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.arlecchino import actions as ar

ID = 10000096


def request(refinement=1, bond_ratio=0.0, active=0):
    r = ActionRequest(action=ar.cast_charged_attack(), active_index=active, party=[
        PartyMember(character=load_character('arlecchino'), weapon=load_weapon('crimsonmoonssemblance', refinement=refinement)),
        PartyMember(character=load_character('bennett'))])
    r = initialize_health(r)
    r.health_states[ID].bond = bond_ratio * r.health_states[ID].maximum
    return r


def step(r, action):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'hit': True})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def bonus(result):
    return sum(u.values.get('damage_bonus', 0) for d in result.damages for u in d.buff_usages
               if u.origin.mechanism_id == f'{SOURCE}.damage')


def test_registration_and_mechanisms():
    assert equipment_registration('weapon:crimsonmoonssemblance').identity == 13512
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_damage_bonus_by_bond(refinement):
    low, high = (8 + 4 * refinement) / 100, (16 + 8 * refinement) / 100
    _, none = step(request(refinement), ar.cast_normal_attack(1))
    _, some = step(request(refinement, .1), ar.cast_normal_attack(1))
    _, full = step(request(refinement, .3), ar.cast_normal_attack(1))
    assert bonus(none) == 0 and bonus(some) == pytest.approx(low) and bonus(full) == pytest.approx(low + high)


def test_charged_attack_grants_bond_once():
    r, first = step(request(), ar.cast_charged_attack())
    assert r.health_states[ID].bond_ratio == pytest.approx(.25)
    assert bonus(first) == 0  # 本次重击伤害结算时尚未获得
    r, _ = step(r, ar.cast_charged_attack())
    assert r.health_states[ID].bond_ratio == pytest.approx(.25)
    r = expire_crimson_moon(r, ID)
    r, _ = step(r, ar.cast_charged_attack())
    assert r.health_states[ID].bond_ratio == pytest.approx(.5)
    off, _ = step(request(active=1), ar.cast_charged_attack())
    assert off.health_states[ID].bond == 0


def test_battle_interval():
    out = simulate_battle(BattleRequest(party=[
        PartyMember(character=load_character('arlecchino'), weapon=load_weapon('crimsonmoonssemblance'))],
        rotations=[Rotation(steps=[ActionCommand(action='charged_attack'), Wait(frames=900)])], log_mode='full'))
    assert out.completed, out.error
    expiry = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'crimsonmoonssemblance.icd']
    assert expiry == [37 + 840]
    assert out.final_state['health'][str(ID)]['bond'] > 0
