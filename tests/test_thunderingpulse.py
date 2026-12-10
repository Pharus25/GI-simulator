"""飞雷之弦振：精炼参数、三种巴印、只增伤普通攻击、到期与按帧战斗（达达利亚持有）。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.thundering_pulse.mechanics import expire_thundering_pulse
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.actions import HitContext
from gi_simulator.skills.tartaglia import actions as tg

TARTAGLIA = 10000033
SOURCE = 'weapon:thunderingpulse'


def request(refinement=1, energy=60):
    r = ActionRequest(action=tg.cast('normal_attack_1'), party=[
        PartyMember(character=load_character('tartaglia'), weapon=load_weapon('thunderingpulse', refinement=refinement)),
        PartyMember(character=load_character('xiangling'))])
    r.equipment_states[TARTAGLIA] = EquipmentState(energy=energy)
    return r


def step(r, action, **update):
    r = r.model_copy(deep=True, update={'action': action, **update})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def buffs(r, damage_type='normal'):
    snapshot = resolve_member_snapshot(r, 0, damage_type=damage_type)
    return {b.name: b for b in snapshot.buffs if b.name.startswith('飞雷之弦振')}


def emblem(r):
    return next((b for n, b in buffs(r).items() if '·' in n), None)


def effect(r):
    return r.equipment_states[TARTAGLIA].effect(SOURCE)


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 15509 and registration.key == 'thunderingpulse'
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_tiers(refinement):
    tiers = [(9 + 3 * refinement), (18 + 6 * refinement), (30 + 10 * refinement)]
    r = request(refinement)
    assert buffs(r)['飞雷之弦振'].attack_percent == pytest.approx((15 + 5 * refinement) / 100)
    assert emblem(r) is None
    r = request(refinement, energy=10)
    assert emblem(r).damage_bonus == pytest.approx(tiers[0] / 100)
    r, _ = step(r, tg.cast('normal_attack_1'))
    assert emblem(r).damage_bonus == pytest.approx(tiers[1] / 100)
    r, _ = step(r, tg.cast('skill'))
    assert emblem(r).damage_bonus == pytest.approx(tiers[2] / 100)
    assert emblem(r).damage_types == ['normal']
    assert not any('·' in name for name in buffs(r, 'charged'))


def test_conditions_and_expiry():
    # 物理普攻同样获得巴印；重击与战技命中不获得。
    r, shot = step(request(), tg.cast('normal_attack_1'))
    assert effect(r).normal and not effect(r).skill
    names = {u.name for u in shot.damages[0].buff_usages}
    assert '飞雷之弦振·飞雷之巴印×1' not in names  # 本次命中时尚未获得
    r, aimed = step(request(), tg.cast('charged_attack'))
    assert not effect(r).normal
    # 巴印只提高普通攻击伤害：满蓄力瞄准射击（重击）不受益。
    r, _ = step(r, tg.cast('normal_attack_1'))
    r, aimed = step(r, tg.cast('charged_attack'))
    assert not any(u.name.startswith('飞雷之弦振·') for u in aimed.damages[0].buff_usages)
    r, normal = step(r, tg.cast('normal_attack_2'))
    assert any(u.name == '飞雷之弦振·飞雷之巴印×1' for u in normal.damages[0].buff_usages)
    # 未命中不获得。
    r, _ = step(request(), tg.cast('normal_attack_1'), hit_contexts=[HitContext(hit=False)])
    assert not effect(r).normal
    # 战技巴印：施放元素战技；达达利亚近战状态再次施放（回到远程状态）同样计为施放战技（gcsim）。
    r, _ = step(request(), tg.cast('skill'))
    assert effect(r).skill
    r = expire_thundering_pulse(r, 'tartaglia', 'skill')
    assert not effect(r).skill
    r, _ = step(r, tg.cast('skill_exit'))
    assert effect(r).skill
    r = expire_thundering_pulse(r, 'tartaglia', 'skill')
    r, _ = step(r, tg.cast('skill'))
    r = expire_thundering_pulse(expire_thundering_pulse(r, 'tartaglia', 'skill'), 'tartaglia', 'normal')
    assert effect(r) == effect(request())


def test_riptide_flash_counts_as_normal_attack():
    # 断流·闪视为普通攻击伤害：受巴印增伤，也能获得普攻巴印。
    flash = tg.damage('riptide_flash', level=10, level_mode='final')
    r, result = step(request(energy=10), flash)
    assert effect(r).normal
    assert any(u.name == '飞雷之弦振·飞雷之巴印×1' for u in result.damages[0].buff_usages)


def test_battle_emblems():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('tartaglia'), weapon=load_weapon('thunderingpulse')),
               PartyMember(character=load_character('xiangling'))],
        equipment_states={'tartaglia': {'energy': 60}},
        rotations=[Rotation(steps=[ActionCommand(action='skill'), ActionCommand(action='normal_attack_1'),
                                   Wait(frames=30), ActionCommand(action='normal_attack_2')])],
        log_mode='full', damage_mode='expected'))
    assert out.completed, out.error
    hits = [e for e in out.logs if e.kind == 'damage' and e.details['action'].startswith('melee_normal')]
    stacks = [next((u['name'][-1] for u in e.details['buff_usages'] if u['name'].startswith('飞雷之弦振·')), '0')
              for e in hits]
    # 战技巴印在第一段即生效；第二段起再加普攻巴印。能量满（60）时没有能量巴印。
    assert stacks == ['1', '2']
    expiries = {e.details['key'] for e in out.logs if e.kind == 'state_expire'}
    assert 'thunderingpulse.skill' not in expiries
    long = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('tartaglia'), weapon=load_weapon('thunderingpulse')),
               PartyMember(character=load_character('xiangling'))],
        equipment_states={'tartaglia': {'energy': 60}},
        rotations=[Rotation(steps=[ActionCommand(action='normal_attack_1'), Wait(frames=700)])], log_mode='full'))
    assert long.completed, long.error
    expired = [e.frame for e in long.logs if e.kind == 'state_expire' and e.details['key'] == 'thunderingpulse.normal']
    hit = next(e.frame for e in long.logs if e.kind == 'damage')
    assert expired == [hit + 300]
