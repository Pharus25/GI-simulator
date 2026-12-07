"""四风原典：精炼参数、在场每 4 秒叠层（至多 4 层）、离场清空与重新上场再叠层。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          load_character, load_weapon, simulate_battle, switch_active_member)
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.klee import actions as klee

KLEE = 10000029
SOURCE = 'weapon:lostprayertothesacredwinds'


def _state(r):
    return r.equipment_states.get(KLEE, EquipmentState()).effect(SOURCE)


def _elem_bonus(r):
    return sum(b.all_elemental_damage_bonus for b in resolve_member_snapshot(r, 0).buffs if b.name.startswith('四风原典·'))


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 14502
    for refinement in range(1, 6):
        load_weapon('lostprayertothesacredwinds', refinement=refinement)
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_refinement_elemental_bonus_by_stacks(refinement):
    per_stack = (6 + 2 * refinement) / 100
    r = ActionRequest(action=klee.cast_normal_attack(1), party=[
        PartyMember(character=load_character('klee'),
                    weapon=load_weapon('lostprayertothesacredwinds', refinement=refinement)),
        PartyMember(character=load_character('zhongli')),
    ])
    assert _elem_bonus(r) == 0.0
    r.equipment_states[KLEE] = EquipmentState(effects={SOURCE: {'stacks': 3}})
    assert _elem_bonus(r) == pytest.approx(3 * per_stack)
    # 离场清空
    switched, _ = switch_active_member(r, 1)
    assert _state(switched).stacks == 0
    assert _elem_bonus(switched) == 0.0


def test_battle_on_field_stacking_cap_and_swap_clear():
    party = [
        PartyMember(character=load_character('klee'), weapon=load_weapon('lostprayertothesacredwinds', refinement=1)),
        PartyMember(character=load_character('zhongli')),
    ]
    # 在场 18 秒（1080 帧），在 240/480/720/960 帧叠到 4 层，之后再切人清空
    steps = [
        Wait(frames=1080),
        ActionCommand(actor='klee', action='normal'),
        Swap(actor='zhongli'),
        Wait(frames=300),
        Swap(actor='klee'),
        ActionCommand(actor='klee', action='normal'),
    ]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))
    assert out.completed, out.error

    normals = [e for e in out.logs if e.kind == 'damage' and e.actor == KLEE]
    assert len(normals) == 2
    first_buffs = normals[0].details.get('buff_usages', [])
    second_buffs = normals[1].details.get('buff_usages', [])
    assert any(b['name'] == '四风原典·无边际的眷顾×4' for b in first_buffs)
    assert not any(b['name'].startswith('四风原典·') for b in second_buffs)
