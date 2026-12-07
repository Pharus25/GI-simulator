"""和璞鸢：精炼参数、在场命中叠层、0.3 秒限频、满 7 层增伤与 6 秒到期。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.catalog.references import resolve_character_id
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.primordial_jade_winged_spear.mechanics import (
    expire_primordial_jade_winged_spear,
)
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.xiao.definition import DEFINITION as XIAO_DEF

XIAO = resolve_character_id('xiao')
SOURCE = 'weapon:primordialjadewingedspear'


def request(refinement=1, *, active=0, hit=True):
    return ActionRequest(
        action=XIAO_DEF.action('normal_attack_2'),
        active_index=active,
        hit=hit,
        party=[
            PartyMember(character=load_character('xiao'),
                        weapon=load_weapon('primordialjadewingedspear', refinement=refinement)),
            PartyMember(character=load_character('zhongli')),
        ],
    )


def step(r, action, *, active=0, hit=True):
    r = r.model_copy(deep=True, update={
        'action': action,
        'caster_index': 0,
        'active_index': active,
        'hit': hit,
    })
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.equipment_states.get(XIAO, EquipmentState()).effect(SOURCE)


def ready(r):
    return expire_primordial_jade_winged_spear(r, 'xiao', 'icd')


def stack_buffs(r):
    buffs = [b for b in resolve_member_snapshot(r, 0).buffs if b.name.startswith('和璞鸢·')]
    return sum(b.attack_percent for b in buffs), sum(b.damage_bonus for b in buffs)


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 13505
    for refinement in range(1, 6):
        load_weapon('primordialjadewingedspear', refinement=refinement)
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_refinements_stacks_and_max_bonus(refinement):
    per_stack = (2.5 + 0.7 * refinement) / 100
    max_dmg = (9 + 3 * refinement) / 100
    r = request(refinement)
    assert stack_buffs(r) == (0, 0)

    # 未命中与后台命中不叠层
    r_miss, _ = step(r, XIAO_DEF.action('normal_attack_2'), hit=False)
    assert state(r_miss).stacks == 0
    r_off, _ = step(r, XIAO_DEF.action('normal_attack_2'), active=1)
    assert state(r_off).stacks == 0

    # 命中叠 1 层，间隔内不重复叠层
    r, _ = step(r, XIAO_DEF.action('normal_attack_2'))
    assert state(r).stacks == 1 and not state(r).ready
    assert stack_buffs(r)[0] == pytest.approx(per_stack)
    assert stack_buffs(r)[1] == 0
    r, _ = step(r, XIAO_DEF.action('normal_attack_2'))
    assert state(r).stacks == 1

    # 叠至 6 层无满层增伤，第 7 层获得满层增伤，超过 7 层保持 7 层
    for _ in range(5):
        r, _ = step(ready(r), XIAO_DEF.action('normal_attack_2'))
    assert state(r).stacks == 6
    assert stack_buffs(r)[0] == pytest.approx(6 * per_stack)
    assert stack_buffs(r)[1] == 0

    r, _ = step(ready(r), XIAO_DEF.action('normal_attack_2'))
    assert state(r).stacks == 7
    assert stack_buffs(r)[0] == pytest.approx(7 * per_stack)
    assert stack_buffs(r)[1] == pytest.approx(max_dmg)

    r, _ = step(ready(r), XIAO_DEF.action('normal_attack_2'))
    assert state(r).stacks == 7

    r = expire_primordial_jade_winged_spear(r, 'xiao', 'stacks')
    assert state(r).stacks == 0
    assert stack_buffs(r) == (0, 0)


def test_battle_stacks_and_expiry():
    party = [
        PartyMember(character=load_character('xiao'), weapon=load_weapon('primordialjadewingedspear')),
        PartyMember(character=load_character('zhongli')),
    ]
    steps = [ActionCommand(action='normal')] * 6 + [Wait(frames=400)]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))
    assert out.completed, out.error
    expiries = [e.frame for e in out.logs
                if e.kind == 'state_expire' and e.details['key'] == 'primordialjadewingedspear.stacks']
    assert len(expiries) == 1
