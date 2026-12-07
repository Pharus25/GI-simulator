"""天空之傲：精炼参数、常驻全伤害提升、爆发后 20 秒 / 至多 8 次真空刃物理伤害。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.skyward_pride.mechanics import expire_skyward_pride
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.eula import actions as eula

EULA = 10000051
SOURCE = 'weapon:skywardpride'


def request(refinement=1):
    return ActionRequest(action=eula.cast_burst(), party=[
        PartyMember(character=load_character('eula'), weapon=load_weapon('skywardpride', refinement=refinement)),
        PartyMember(character=load_character('zhongli'))])


def state(r):
    return r.equipment_states.get(EULA, EquipmentState()).effect(SOURCE)


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 12501
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_damage_bonus_and_window(refinement):
    r = request(refinement)
    buffs = resolve_member_snapshot(r, 0).buffs
    assert sum(b.damage_bonus for b in buffs if b.name == '天空之傲') == pytest.approx((6 + 2 * refinement) / 100)

    r = apply_action_result(r, calculate_action(r))
    assert state(r).window and state(r).blades_left == 8

    r = expire_skyward_pride(r, 'eula')
    assert not state(r).window and state(r).blades_left == 0


def test_battle_vacuum_blades_cap_at_8_and_reset_on_burst():
    party = [PartyMember(character=load_character('eula'), weapon=load_weapon('skywardpride')),
             PartyMember(character=load_character('zhongli'))]
    # 爆发后打 10 次普攻，真空刃至多触发 8 次，1 帧后出伤。
    steps = [ActionCommand(action='burst')] + [ActionCommand(action='normal')] * 10 + [Wait(frames=120)]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))
    assert out.completed, out.error
    blades = [e for e in out.logs if e.kind == 'damage' and e.details['skill'] == '天空之傲·真空刃']
    assert len(blades) == 8
    assert all(b.details['element'] == 'none' for b in blades)
