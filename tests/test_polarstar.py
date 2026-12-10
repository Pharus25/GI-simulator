"""冬极白星：精炼战技与爆发增伤、四类伤害独立叠层（12 秒）与多持有者隔离。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.catalog.references import resolve_character_id
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.polar_star.mechanics import expire_polar_star
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.ganyu import actions as ganyu
from gi_simulator.skills.yoimiya import actions as yoimiya

GANYU = resolve_character_id('ganyu')
YOIMIYA = resolve_character_id('yoimiya')
SOURCE = 'weapon:polarstar'


def request(refinement=1):
    return ActionRequest(action=ganyu.cast_normal(1), party=[
        PartyMember(character=load_character('ganyu'), weapon=load_weapon('polarstar', refinement=refinement)),
        PartyMember(character=load_character('yoimiya'), weapon=load_weapon('polarstar', refinement=refinement)),
    ])


def step(r, action, *, caster=0, active=0, hit=True):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': caster, 'active_index': active, 'hit': hit})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r, char_id=GANYU):
    return r.equipment_states.get(char_id, EquipmentState()).effect(SOURCE)


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 15507
    for refinement in range(1, 6):
        load_weapon('polarstar', refinement=refinement)
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_skill_burst_bonus_and_four_independent_stacks(refinement):
    dmg_bonus = (9 + 3 * refinement) / 100
    s1 = (7.5 + 2.5 * refinement) / 100
    tiers = (s1, 2 * s1, 3 * s1, (36 + 12 * refinement) / 100)

    r = request(refinement)
    buffs = resolve_member_snapshot(r, 0, damage_type='skill').buffs
    dmg_buff = next(b for b in buffs if b.name == '冬极白星')
    assert dmg_buff.damage_bonus == pytest.approx(dmg_bonus)
    assert set(dmg_buff.damage_types) == {'skill', 'burst'}

    # 后台与未命中不叠层
    r, _ = step(r, ganyu.cast_normal(1), active=1)
    assert not state(r).normal
    r, _ = step(r, ganyu.cast_normal(1), hit=False)
    assert not state(r).normal

    # 普攻 -> 重击 -> 战技 -> 爆发依次叠至 1/2/3/4 层，重复普攻不额外加层
    actions = [
        ('normal', ganyu.cast_normal(1)),
        ('charged', ganyu.cast_frostflake()),
        ('skill', ganyu.cast_skill()),
        ('burst', ganyu.cast_shard()),
    ]
    for count, (kind, action) in enumerate(actions, start=1):
        if kind == 'burst':
            r, _ = step(r, ganyu.cast_burst())
        r, _ = step(r, action)
        assert getattr(state(r), kind) is True
        assert state(r, YOIMIYA) == state(ActionRequest(action=ganyu.cast_normal(1), party=r.party), YOIMIYA)
        stack_buff = next(b for b in resolve_member_snapshot(r, 0).buffs if b.name.startswith('冬极白星·白夜极星'))
        assert stack_buff.attack_percent == pytest.approx(tiers[count - 1])

    r, _ = step(r, ganyu.cast_normal(2))
    stack_buff = next(b for b in resolve_member_snapshot(r, 0).buffs if b.name.startswith('冬极白星·白夜极星'))
    assert stack_buff.attack_percent == pytest.approx(tiers[3])

    # 独立到期：普攻到期后降至 3 层
    r = expire_polar_star(r, 'ganyu', 'normal')
    assert not state(r).normal and state(r).charged and state(r).skill and state(r).burst
    stack_buff = next(b for b in resolve_member_snapshot(r, 0).buffs if b.name.startswith('冬极白星·白夜极星'))
    assert stack_buff.attack_percent == pytest.approx(tiers[2])


def test_battle_stack_expiry():
    party = [PartyMember(character=load_character('ganyu'), weapon=load_weapon('polarstar'))]
    steps = [
        ActionCommand(action='normal'),
        ActionCommand(action='skill'),
        Wait(frames=1200),
    ]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))
    assert out.completed, out.error
    expiries = [e.details['key'] for e in out.logs if e.kind == 'state_expire']
    assert 'polarstar.normal' in expiries
    assert 'polarstar.skill' in expiries
