"""尘光七谕：精炼参数、常驻攻击力、造盾先导之光（场上全额/后台魔导半额/上限）、14 秒回能与到期。"""
import pytest

from gi_simulator import ActionRequest, PartyMember, apply_action_result, calculate_action, load_character, load_weapon
from gi_simulator.engine.member_stats import resolve_member_snapshot, resolve_member_stats
from gi_simulator.equipment.weapons.angelos_heptades.mechanics import expire_angelos_heptades
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models import Buff
from gi_simulator.models.events import ShieldEvent
from gi_simulator.equipment.runtime import on_event
from gi_simulator.skills.nicole import actions as nicole

SOURCE = 'weapon:angelosheptades'
NICOLE_ID = 10000131


def make_request(refinement=1, *, active_index=0, teammates=('fischl', 'bennett'), action=None, extra_atk=0.0):
    party = [
        PartyMember(
            character=load_character('nicole'),
            weapon=load_weapon('angelosheptades', refinement=refinement),
            buffs=[Buff(name='test_atk', attack_percent=extra_atk)] if extra_atk else [],
        ),
        *[PartyMember(character=load_character(k)) for k in teammates],
    ]
    return ActionRequest(
        action=action or nicole.cast_skill(level=1),
        party=party,
        active_index=active_index,
    )


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 14523
    assert registration.metadata.name == '尘光七谕'
    mechanisms = resolve(registration.mechanisms_loader)
    assert any(m.get('snapshot') == 'live' for m in mechanisms)
    for mechanism in mechanisms:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_atk_shield_light_hexerei_and_energy(refinement):
    expected_atk = (9 + 3 * refinement) / 100
    per_1000 = 7 + 3 * refinement
    max_bonus = 18 + 8 * refinement
    expected_energy = 13.0 + refinement

    # 常驻攻击力
    r0 = make_request(refinement)
    snap0 = resolve_member_snapshot(r0, 0)
    assert sum(b.attack_percent for b in snap0.buffs if '尘光七谕' in b.name) == pytest.approx(expected_atk)
    assert not any('先导之光' in b.name for b in snap0.buffs)

    # 尼可施放战技产生护盾事件，触发先导之光与回能
    res1 = calculate_action(r0)
    assert len(res1.energy_events) == 1
    assert res1.energy_events[0].target_id == NICOLE_ID
    assert res1.energy_events[0].amount == pytest.approx(expected_energy)

    r1 = apply_action_result(r0, res1)
    state1 = r1.equipment_states[NICOLE_ID].effect(SOURCE)
    assert state1.light_active is True
    assert state1.energy_ready is False
    atk_after = resolve_member_stats(r1, 0, non_extra=True)['attack']
    expected_bonus = min(atk_after / 1000.0 * per_1000, max_bonus)
    assert state1.cached_bonus == pytest.approx(expected_bonus)

    # 场上角色（index=0）吃全额；后台魔导角色（fischl, index=1）吃 50%；后台非魔导（bennett, index=2）吃 0
    assert sum(
        b.damage_bonus for b in resolve_member_snapshot(r1, 0).buffs if '先导之光' in b.name
    ) == pytest.approx(expected_bonus / 100)
    assert sum(
        b.damage_bonus for b in resolve_member_snapshot(r1, 1).buffs if '先导之光' in b.name
    ) == pytest.approx(expected_bonus * 0.5 / 100)
    assert sum(
        b.damage_bonus for b in resolve_member_snapshot(r1, 2).buffs if '先导之光' in b.name
    ) == 0.0

    # 14 秒冷却内再次造盾不回能
    res2 = calculate_action(r1)
    assert res2.energy_events == []

    # 冷却结束后再次造盾恢复能量
    r2_ready = expire_angelos_heptades(apply_action_result(r1, res2), NICOLE_ID, 'energy_icd')
    res3 = calculate_action(r2_ready)
    assert len(res3.energy_events) == 1
    assert res3.energy_events[0].amount == pytest.approx(expected_energy)

    # 先导之光到期后清空
    r_exp = expire_angelos_heptades(apply_action_result(r2_ready, res3), NICOLE_ID, 'light')
    assert r_exp.equipment_states[NICOLE_ID].effect(SOURCE).light_active is False
    assert not any('先导之光' in b.name for b in resolve_member_snapshot(r_exp, 0).buffs)


def test_cap_and_teammate_shield_ignored():
    # 高攻击力触发增伤上限
    r_high = make_request(1, extra_atk=5000.0)
    r_after = apply_action_result(r_high, calculate_action(r_high))
    assert r_after.equipment_states[NICOLE_ID].effect(SOURCE).cached_bonus == pytest.approx(26.0)

    # 队友创造的护盾不触发
    r0 = make_request(1)
    bennett_id = r0.party[2].character.id
    effects = on_event(r0, ShieldEvent(source_id=bennett_id, element='pyro', absorption=1000, duration=10))
    assert effects.state_changes == []
    assert effects.energy_events == []
