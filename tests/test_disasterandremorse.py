"""灾悔：精炼增伤、施放战技触发、普攻与战技/爆发互相延长、退场解除与魔导·秘仪。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, HitContext, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.catalog.references import resolve_character_id
from gi_simulator.engine.effects import apply_equipment_changes
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.runtime import on_switch
from gi_simulator.equipment.weapons.disaster_and_remorse.mechanics import expire_disaster_and_remorse
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.skills.xiao import actions as xiao
from gi_simulator.skills.xiao.definition import DEFINITION as XIAO_DEF

XIAO = resolve_character_id('xiao')
SOURCE = 'weapon:disasterandremorse'


def request(refinement=1, *, teammate='zhongli', hit=True):
    return ActionRequest(
        action=xiao.cast_skill(),
        hit_contexts=[HitContext(hit=hit)],
        party=[
            PartyMember(character=load_character('xiao'),
                        weapon=load_weapon('disasterandremorse', refinement=refinement)),
            PartyMember(character=load_character(teammate)),
        ],
    )


def step(r, action, *, hit=True):
    r = r.model_copy(deep=True, update={
        'action': action,
        'caster_index': 0,
        'hit_contexts': [HitContext(hit=hit)],
    })
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.equipment_states.get(XIAO, EquipmentState()).effect(SOURCE)


def active_bonuses(r):
    na_res = calculate_action(r.model_copy(deep=True, update={
        'action': XIAO_DEF.action('normal_attack_2'), 'hit_contexts': None}))
    sk_res = calculate_action(r.model_copy(deep=True, update={
        'action': xiao.cast_skill(), 'hit_contexts': None}))
    na = sum(u.values.get('damage_bonus', 0) for u in na_res.damages[0].buff_usages if u.name == '灾悔·无赦')
    skill = sum(u.values.get('damage_bonus', 0) for u in sk_res.damages[0].buff_usages if u.name == '灾悔·无愈')
    return na, skill


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 13517
    for refinement in range(1, 6):
        load_weapon('disasterandremorse', refinement=refinement)
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_refinements_extend_and_leave(refinement):
    expected = (30 + 10 * refinement) / 100
    r = request(refinement)
    assert not state(r).path_of_conflict and not state(r).unforgivable and not state(r).irreparable

    # 施放战技触发：战技自身吃到「无愈」，战技命中延长「无赦」
    r, res = step(r, xiao.cast_skill())
    assert state(r).path_of_conflict and state(r).unforgivable and state(r).irreparable
    assert not state(r).ready and not state(r).skill_burst_ready
    assert any(u.name == '灾悔·无愈' for u in res.damages[0].buff_usages)
    assert active_bonuses(r) == (pytest.approx(expected), pytest.approx(expected))

    # 普攻命中延长「无愈」
    r, res_na = step(r, XIAO_DEF.action('normal_attack_2'))
    assert not state(r).na_ca_ready
    assert any(u.name == '灾悔·无赦' for u in res_na.damages[0].buff_usages)

    # 退场解除「无赦」与「无愈」
    r_left = r.model_copy(deep=True, update={'active_index': 1})
    apply_equipment_changes(r_left, on_switch(r, 1), ActionEffects())
    assert not state(r_left).path_of_conflict and not state(r_left).unforgivable and not state(r_left).irreparable
    assert active_bonuses(r_left) == (0, 0)

    # 冷却到期恢复可再次触发
    r_cd = expire_disaster_and_remorse(r_left, 'xiao', 'cooldown')
    assert state(r_cd).ready


def test_secret_rite_increases_bonus_by_75_percent():
    r = ActionRequest(
        action=xiao.cast_skill(),
        hit_contexts=[HitContext(hit=True)],
        party=[
            PartyMember(character=load_character('xiao'), weapon=load_weapon('disasterandremorse', refinement=1)),
            PartyMember(character=load_character('fischl')),
            PartyMember(character=load_character('sucrose')),
        ],
    )
    r, _ = step(r, xiao.cast_skill())
    assert state(r).rite
    na, skill = active_bonuses(r)
    assert na == pytest.approx(0.4 * 1.75)
    assert skill == pytest.approx(0.4 * 1.75)


def test_battle_extend_and_swap_clear():
    party = [
        PartyMember(character=load_character('xiao'), weapon=load_weapon('disasterandremorse')),
        PartyMember(character=load_character('zhongli')),
    ]
    # 战技后打 2 次普攻延长「无愈」到超过 3 秒，再等待到期
    steps = [ActionCommand(action='skill'), ActionCommand(action='normal'),
             ActionCommand(action='normal'), Wait(frames=360)]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))
    assert out.completed, out.error
    unforgivable_exp = [e.frame for e in out.logs
                        if e.kind == 'state_expire' and e.details['key'] == 'disasterandremorse.unforgivable']
    irreparable_exp = [e.frame for e in out.logs
                       if e.kind == 'state_expire' and e.details['key'] == 'disasterandremorse.irreparable']
    assert len(unforgivable_exp) == 1 and len(irreparable_exp) == 1
    assert irreparable_exp[0] > unforgivable_exp[0]

    # 退场立即解除，不再吃到无赦/无愈
    steps_swap = [ActionCommand(action='skill'), Swap(actor='zhongli'), Wait(frames=60),
                  Swap(actor='xiao'), ActionCommand(action='normal')]
    out_swap = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps_swap)], log_mode='full'))
    assert out_swap.completed, out_swap.error
    last_na = [e for e in out_swap.logs if e.kind == 'damage' and e.actor == XIAO][-1]
    assert not any(u['name'].startswith('灾悔·') for u in last_na.details['buff_usages'])
