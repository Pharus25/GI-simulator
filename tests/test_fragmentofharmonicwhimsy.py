"""谐律异想断章：二件套攻击力、四件套随生命之契变化叠层与到期。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, artifacts_from_stats, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.health import apply_health_changes, initialize_health
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.artifacts.harmonic_whimsy.definition import MECHANISMS, SOURCE
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.health import HealthChange
from gi_simulator.skills.arlecchino import actions as ar

ID = 10000096


def build(count=4):
    return artifacts_from_stats(main_stats=dict(sands='attack_percent', goblet='pyro_damage_bonus', circlet='crit_rate'),
                                substats={}, sets={'fragmentofharmonicwhimsy': count})


def request(count=4):
    r = ActionRequest(action=ar.cast_normal_attack(1), party=[
        PartyMember(character=load_character('arlecchino'), artifacts=build(count))])
    return initialize_health(r)


def stacks(r):
    state = r.equipment_states.get(ID)
    return state.effect(SOURCE).stacks if state is not None else 0


def bond(r, amount, reason='bond'):
    maximum = r.health_states[ID].maximum
    r, _, _ = apply_health_changes(r, [HealthChange(source_id=ID, target_id=ID, amount=amount * maximum, reason=reason)])
    return r


def test_registration_and_two_pieces():
    assert equipment_registration('artifact:fragmentofharmonicwhimsy').identity == 15035
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])
    buffs = resolve_member_snapshot(request(2), 0).buffs
    assert any(b.attack_percent == pytest.approx(.18) for b in buffs)


def test_four_pieces_stack_on_bond_changes():
    r = bond(request(), .5)
    assert stacks(r) == 1
    r = bond(r, -.1)
    r = bond(r, .2)
    r = bond(r, .2)
    assert stacks(r) == 3
    whimsy = [b for b in resolve_member_snapshot(r, 0).buffs if b.name.startswith('谐律异想断章') and not b.name.endswith('件套')]
    assert [b.damage_bonus for b in whimsy] == [pytest.approx(.54)]
    # 生命之契为零时的治疗与普通扣血不叠层。
    r = bond(request(), -.1)
    r = bond(r, -.1, 'drain')
    assert stacks(r) == 0
    assert stacks(bond(request(2), .5)) == 0


def test_battle_stacks_expire_after_six_seconds():
    out = simulate_battle(BattleRequest(party=[
        PartyMember(character=load_character('arlecchino'), artifacts=build())],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), ActionCommand(action='charged_attack'),
                                   Wait(frames=500)])], log_mode='full'))
    assert out.completed, out.error
    expiry = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'fragmentofharmonicwhimsy.stacks']
    absorb = next(e.frame for e in out.logs if e.kind == 'state' and e.details.get('key') == 'arlecchino.absorb')
    assert expiry == [absorb + 360]
