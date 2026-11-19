"""若水：精炼参数、常驻生命值与增伤（前后台均生效）、伤害结算与按帧战斗。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.engine.member_stats import collect_member_buffs, resolve_member_stats
from gi_simulator.equipment.weapons.aqua_simulacra.definition import MECHANISMS
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.yelan import actions as yelan


def request(refinement=1, weapon='aquasimulacra'):
    return ActionRequest(action=yelan.cast_skill(), party=[
        PartyMember(character=load_character('yelan'), weapon=load_weapon(weapon, refinement=refinement)),
        PartyMember(character=load_character('xingqiu'))])


def buffs(r, index=0):
    return {b.name: b for b in collect_member_buffs(r, index) if b.name.startswith('若水')}


def test_registration_and_mechanisms():
    assert equipment_registration('weapon:aquasimulacra').identity == 15508
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_refinement_parameters(refinement):
    found = buffs(request(refinement))
    assert found['若水·生命值'].hp_percent == pytest.approx((12 + 4 * refinement) / 100)
    assert found['若水·增伤'].damage_bonus == pytest.approx((15 + 5 * refinement) / 100)


def test_bonus_applies_on_and_off_field_but_only_to_holder():
    r = request()
    r.active_index = 1
    assert set(buffs(r)) == {'若水·生命值', '若水·增伤'}
    assert not buffs(r, 1)


def test_damage_and_hp_enter_calculation():
    r = request()
    result = calculate_action(r)
    breakdown = result.damages[0].breakdown
    assert breakdown.damage_bonus_multiplier == pytest.approx(1.2)
    base = load_character('yelan')
    plain = ActionRequest(action=yelan.cast_skill(), party=[PartyMember(character=base)])
    assert resolve_member_stats(r, 0)['hp'] > resolve_member_stats(plain, 0)['hp']


def test_battle_runs_with_weapon():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('yelan'), weapon=load_weapon('aquasimulacra'))],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=60)])], log_mode='attacks'))
    assert out.completed, out.error
    usages = [u['name'] for e in out.logs if e.kind == 'damage' for u in e.details.get('buff_usages', [])]
    assert '若水·增伤' in usages
