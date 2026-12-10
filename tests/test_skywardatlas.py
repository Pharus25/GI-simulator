"""天空之卷：精炼全元素伤害加成、普攻命中触发 6 次高天流云物理伤害、锁面板与 30 秒冷却。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          load_character, load_weapon, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.klee import actions as klee

SOURCE = 'weapon:skywardatlas'


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 14501
    for refinement in range(1, 6):
        load_weapon('skywardatlas', refinement=refinement)
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_permanent_elemental_damage_by_refinement(refinement):
    r = ActionRequest(action=klee.cast_normal_attack(1), party=[
        PartyMember(character=load_character('klee'), weapon=load_weapon('skywardatlas', refinement=refinement)),
    ])
    buffs = resolve_member_snapshot(r, 0).buffs
    assert sum(b.all_elemental_damage_bonus for b in buffs if b.name == '天空之卷') == pytest.approx(
        (9 + 3 * refinement) / 100
    )


def test_battle_cloud_proc_count_timing_and_cooldown():
    party = [
        PartyMember(character=load_character('klee'), weapon=load_weapon('skywardatlas', refinement=1)),
        PartyMember(character=load_character('zhongli')),
    ]
    # 连续普攻直到触发（50% 概率），然后等待足够久观察 6 次伤害与 30 秒冷却
    steps = [ActionCommand(action='normal')] * 12 + [Wait(frames=1900)] + [ActionCommand(action='normal')] * 12 + [
        Wait(frames=950)
    ]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], seed=7, log_mode='full'))
    assert out.completed, out.error

    clouds = [e for e in out.logs if e.kind == 'damage' and e.details['skill'] == '天空之卷·浮游四方的灵云']
    # 两轮各最多 6 次，总共应为 6 的倍数且至少触发一轮
    assert len(clouds) >= 6
    assert len(clouds) % 6 == 0
    assert all(c.details['element'] == 'none' for c in clouds)
    # 第一轮 6 次间隔应严格为 147 帧
    for a, b in zip(clouds[:5], clouds[1:6]):
        assert b.frame - a.frame == 147


def test_off_field_and_non_normal_do_not_trigger():
    party = [
        PartyMember(character=load_character('klee'), weapon=load_weapon('skywardatlas', refinement=5)),
        PartyMember(character=load_character('zhongli')),
    ]
    # 仅施放战技与爆发后切人后台，不打普攻
    steps = [
        ActionCommand(actor='klee', action='skill'),
        ActionCommand(actor='klee', action='burst'),
        Swap(actor='zhongli'),
        ActionCommand(actor='zhongli', action='normal'),
        Wait(frames=400),
    ]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], seed=42, log_mode='full'))
    assert out.completed, out.error
    clouds = [e for e in out.logs if e.kind == 'damage' and e.details['skill'] == '天空之卷·浮游四方的灵云']
    assert len(clouds) == 0
