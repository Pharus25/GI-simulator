"""天空之翼：精炼暴击伤害、攻击命中概率触发 125% 物理伤害与冷却。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          load_character, load_weapon, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.yoimiya import actions as yoimiya

SOURCE = 'weapon:skywardharp'


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 15501
    for refinement in range(1, 6):
        load_weapon('skywardharp', refinement=refinement)
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_crit_damage_by_refinement(refinement):
    r = ActionRequest(action=yoimiya.cast_normal_attack(1), party=[
        PartyMember(character=load_character('yoimiya'),
                    weapon=load_weapon('skywardharp', refinement=refinement)),
    ])
    buffs = resolve_member_snapshot(r, 0).buffs
    assert sum(b.crit_damage for b in buffs if b.name == '天空之翼') == pytest.approx((15 + 5 * refinement) / 100)


def test_battle_proc_and_cooldown():
    # R5 触发概率 100%、冷却 2 秒（120 帧）
    party = [
        PartyMember(character=load_character('yoimiya'), weapon=load_weapon('skywardharp', refinement=5)),
        PartyMember(character=load_character('venti')),
    ]
    steps = [ActionCommand(action='normal')] * 10 + [Wait(frames=120)]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], seed=42, log_mode='full'))
    assert out.completed, out.error

    procs = [e for e in out.logs if e.kind == 'damage' and e.details['skill'] == '天空之翼·回响长天的诗歌']
    assert len(procs) >= 1
    assert all(p.details['element'] == 'none' for p in procs)
    for a, b in zip(procs, procs[1:]):
        assert b.frame - a.frame >= 120


def test_off_field_does_not_trigger():
    # 后台爆发持续伤害（如温迪后台）不触发天空之翼物理伤害
    party = [
        PartyMember(character=load_character('yoimiya')),
        PartyMember(character=load_character('venti'), weapon=load_weapon('skywardharp', refinement=5)),
    ]
    steps = [
        Swap(actor='venti'),
        ActionCommand(actor='venti', action='burst'),
        Swap(actor='yoimiya'),
        ActionCommand(actor='yoimiya', action='normal'),
        Wait(frames=300),
    ]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], seed=42, log_mode='full'))
    assert out.completed, out.error
    procs = [e for e in out.logs if e.kind == 'damage' and e.details['skill'] == '天空之翼·回响长天的诗歌']
    # 温迪仅在切人前爆发首帧可能在场（但爆发命中在切人后），退场后命中不应触发
    assert len(procs) == 0
