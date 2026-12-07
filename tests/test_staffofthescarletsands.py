"""赤沙之杖：精炼精通转攻击力、战技命中叠层（0.3 秒至多 3 次）、10 秒到期。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, HitContext, PartyMember,
                          Rotation, Wait, apply_action_result, calculate_action, load_character, load_weapon,
                          simulate_battle)
from gi_simulator.catalog.references import resolve_character_id
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.staff_of_the_scarlet_sands.mechanics import (
    expire_staff_of_the_scarlet_sands,
)
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.cyno import actions as cyno
from gi_simulator.skills.cyno.definition import DEFINITION as CYNO_DEF

CYNO = resolve_character_id('cyno')
SOURCE = 'weapon:staffofthescarletsands'


def request(refinement=1, *, active=0, hit=True, em=200):
    return ActionRequest(
        action=cyno.cast_skill(),
        active_index=active,
        hit_contexts=[HitContext(hit=hit)],
        party=[
            PartyMember(
                character=load_character('cyno'),
                weapon=load_weapon('staffofthescarletsands', refinement=refinement),
                buffs=[Buff(name='EM', elemental_mastery=em)],
            ),
            PartyMember(character=load_character('zhongli')),
        ],
    )


def step(r, action, *, active=0, hit=True):
    r = r.model_copy(deep=True, update={
        'action': action,
        'caster_index': 0,
        'active_index': active,
        'hit_contexts': [HitContext(hit=hit)],
    })
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.equipment_states.get(CYNO, EquipmentState()).effect(SOURCE)


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 13511
    for refinement in range(1, 6):
        load_weapon('staffofthescarletsands', refinement=refinement)
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_em_conversion_and_skill_stacks(refinement):
    base_ratio = (39 + 13 * refinement) / 100
    stack_ratio = (21 + 7 * refinement) / 100
    r = request(refinement, em=200)
    atk_0 = resolve_member_snapshot(r, 0).stats['attack']

    # 普攻与后台战技不叠层
    r_na, _ = step(r, CYNO_DEF.action('normal_attack_1'))
    assert state(r_na).stacks == 0
    r_off, _ = step(r, cyno.cast_skill(), active=1)
    assert state(r_off).stacks == 0

    # 战技命中叠层，每层增加 stack_ratio * EM 的攻击力，至多 3 层
    r, _ = step(r, cyno.cast_skill())
    assert state(r).stacks == 1 and state(r).icd_count == 1
    assert resolve_member_snapshot(r, 0).stats['attack'] == pytest.approx(atk_0 + 200 * stack_ratio)

    r, _ = step(r, cyno.cast_skill())
    r, _ = step(r, cyno.cast_skill())
    assert state(r).stacks == 3 and state(r).icd_count == 3
    assert resolve_member_snapshot(r, 0).stats['attack'] == pytest.approx(atk_0 + 200 * 3 * stack_ratio)
    assert base_ratio > 0

    # 10 秒后清零层数
    r = expire_staff_of_the_scarlet_sands(r, 'cyno', 'stacks')
    assert state(r).stacks == 0
    assert resolve_member_snapshot(r, 0).stats['attack'] == pytest.approx(atk_0)


def test_battle_stacks_and_expiry():
    party = [
        PartyMember(character=load_character('cyno'), weapon=load_weapon('staffofthescarletsands'),
                    buffs=[Buff(name='EM', elemental_mastery=200)]),
        PartyMember(character=load_character('zhongli')),
    ]
    steps = [ActionCommand(action='skill'), Wait(frames=650)]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))
    assert out.completed, out.error
    expiries = [e.frame for e in out.logs
                if e.kind == 'state_expire' and e.details['key'] == 'staffofthescarletsands.stacks']
    assert len(expiries) == 1
