"""狼的末路：精炼参数、常驻攻击力、命中低生命值敌人（显式输入）时全队攻击力提升与 30 秒冷却。"""
import pytest

from gi_simulator import (ActionRequest, PartyMember, apply_action_result, calculate_action, load_character,
                          load_weapon)
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.wolfs_gravestone.mechanics import expire_wolfs_gravestone
from gi_simulator.equipment.weapons.wolfs_gravestone.models import WolfsGravestoneInputs
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.diluc import actions as diluc

DILUC = 10000016
SOURCE = 'weapon:wolfsgravestone'


def request(refinement=1, *, low_hp=False):
    inputs = {DILUC: {SOURCE: WolfsGravestoneInputs(enemy_low_hp=low_hp)}} if low_hp else {}
    return ActionRequest(
        action=diluc.cast_normal_attack(1),
        equipment_inputs=inputs,
        party=[
            PartyMember(character=load_character('diluc'), weapon=load_weapon('wolfsgravestone', refinement=refinement)),
            PartyMember(character=load_character('bennett')),
        ],
    )


def state(r):
    return r.equipment_states.get(DILUC, EquipmentState()).effect(SOURCE)


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 12502
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_tiers_and_party_attack_buff(refinement):
    atk_pct = (15 + 5 * refinement) / 100
    party_atk = (30 + 10 * refinement) / 100
    r = request(refinement, low_hp=False)
    buffs = resolve_member_snapshot(r, 0).buffs
    assert sum(b.attack_percent for b in buffs if b.name == '狼的末路') == pytest.approx(atk_pct)

    # 未处于低生命值状态时不触发。
    r = apply_action_result(r, calculate_action(r))
    assert state(r).ready
    assert not any(b.name == '狼的末路·如狼般狩猎者' for b in resolve_member_snapshot(r, 1).buffs)

    # 显式传入 enemy_low_hp=True 时触发全队增益，并消费输入、进入 30 秒冷却。
    r_low = request(refinement, low_hp=True)
    r_low = apply_action_result(r_low, calculate_action(r_low))
    assert not state(r_low).ready
    assert SOURCE not in r_low.equipment_inputs.get(DILUC, {})
    for idx in range(2):
        assert any(b.name == '狼的末路·如狼般狩猎者' and b.attack_percent == pytest.approx(party_atk)
                   for b in resolve_member_snapshot(r_low, idx).buffs)

    # 冷却中再次传入 enemy_low_hp=True 不重复触发。
    r_cd = r_low.model_copy(deep=True, update={
        'equipment_inputs': {DILUC: {SOURCE: WolfsGravestoneInputs(enemy_low_hp=True)}},
    })
    r_cd = apply_action_result(r_cd, calculate_action(r_cd))
    assert not state(r_cd).ready
    assert SOURCE not in r_cd.equipment_inputs.get(DILUC, {})

    r_ready = expire_wolfs_gravestone(r_cd, 'diluc')
    assert state(r_ready).ready
