"""天空之脊：精炼暴击率、12% 普攻攻速、50% 概率触发真空刃（2 秒冷却）。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          load_character, load_weapon, simulate_battle)
from gi_simulator.catalog.references import resolve_character_id
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.arlecchino import actions as arlecchino

ARLECCHINO = resolve_character_id('arlecchino')
SOURCE = 'weapon:skywardspine'


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 13502
    for refinement in range(1, 6):
        load_weapon('skywardspine', refinement=refinement)
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_crit_rate_by_refinement(refinement):
    r = ActionRequest(action=arlecchino.cast_normal_attack(1), party=[
        PartyMember(character=load_character('arlecchino'),
                    weapon=load_weapon('skywardspine', refinement=refinement)),
    ])
    buffs = resolve_member_snapshot(r, 0).buffs
    assert sum(b.crit_rate for b in buffs if b.name == '天空之脊') == pytest.approx((6 + 2 * refinement) / 100)


def test_battle_attack_speed_and_vacuum_blade():
    party_spine = [PartyMember(character=load_character('arlecchino'), weapon=load_weapon('skywardspine', refinement=1))]
    party_base = [PartyMember(character=load_character('arlecchino'), weapon=load_weapon('favoniuslance', refinement=1))]
    steps = [ActionCommand(action='normal')] * 12 + [Wait(frames=120)]

    out_spine = simulate_battle(BattleRequest(party=party_spine, rotations=[Rotation(steps=steps)],
                                              seed=42, log_mode='full'))
    out_base = simulate_battle(BattleRequest(party=party_base, rotations=[Rotation(steps=steps)],
                                             seed=42, log_mode='full'))
    assert out_spine.completed and out_base.completed
    # 12% 普攻攻速缩短普攻总耗时
    assert out_spine.duration_frames < out_base.duration_frames

    blades = [e for e in out_spine.logs if e.kind == 'damage' and e.details['skill'] == '天空之脊·真空刃']
    assert len(blades) >= 1
    assert all(b.details['element'] == 'none' for b in blades)
    # 任意两次真空刃间隔不少于 120 帧（2 秒冷却）
    for a, b in zip(blades, blades[1:]):
        assert b.frame - a.frame >= 120
