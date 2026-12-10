"""溢彩心念：精炼参数、常驻攻击力、下落/战技爆发触发下落暴伤与命中后 0.1 秒解除。"""
import pytest

from gi_simulator import ActionRequest, PartyMember, apply_action_result, calculate_action, load_character, load_weapon
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.weapons.vivid_notions.definition import CLEAR_KEY
from gi_simulator.equipment.weapons.vivid_notions.mechanics import expire_vivid_notions
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models import HitContext
from gi_simulator.skills.xianyun import actions as xianyun

SOURCE = 'weapon:vividnotions'
XIANYUN_ID = 10000093


def make_request(refinement=1, *, action=None, hit=True):
    return ActionRequest(
        action=action or xianyun.cast_high_plunge(level=1),
        party=[
            PartyMember(
                character=load_character('xianyun'),
                weapon=load_weapon('vividnotions', refinement=refinement),
            ),
        ],
        hit_contexts=[HitContext(hit=hit)],
    )


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 14519
    assert registration.metadata.name == '溢彩心念'
    mechanisms = resolve(registration.mechanisms_loader)
    assert any(m.get('snapshot') == 'live' for m in mechanisms)
    for mechanism in mechanisms:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_atk_and_plunge_crit_damage_buffs(refinement):
    expected_atk = (21 + 7 * refinement) / 100
    expected_plunge_cd = (21 + 7 * refinement) / 100
    expected_sb_cd = (30 + 10 * refinement) / 100

    # 常驻攻击力
    r0 = make_request(refinement, action=xianyun.cast_skill(level=1))
    buffs0 = resolve_member_snapshot(r0, 0, damage_type='skill').buffs
    assert sum(b.attack_percent for b in buffs0 if '溢彩心念' in b.name) == pytest.approx(expected_atk)
    assert not any(b.crit_damage for b in buffs0 if '溢彩心念' in b.name)

    # 施放战技激活「苍暮之辉」，仅作用于下落攻击
    res_skill = calculate_action(r0)
    r1 = apply_action_result(r0, res_skill)
    assert r1.equipment_states[XIANYUN_ID].effect(SOURCE).skill_burst_active is True
    assert r1.equipment_states[XIANYUN_ID].effect(SOURCE).plunge_active is False
    assert sum(
        b.crit_damage for b in resolve_member_snapshot(r1, 0, damage_type='skill').buffs if '溢彩心念' in b.name
    ) == 0.0
    assert sum(
        b.crit_damage for b in resolve_member_snapshot(r1, 0, damage_type='plunge').buffs if '溢彩心念' in b.name
    ) == pytest.approx(expected_sb_cd)

    # 下坠期间碰撞不触发 0.1s 解除
    r_col_req = r1.model_copy(update={'action': xianyun.plunge_collision(level=1)})
    res_col = calculate_action(r_col_req)
    assert not any(e.key == CLEAR_KEY for e in res_col.state_events)

    # 进行下落攻击：施放时开启「初霞之彩」，本次坠地冲击同时吃到两层下落暴伤，并在命中后产生 0.1s 解除事件
    r_plunge_req = r1.model_copy(update={'action': xianyun.cast_high_plunge(level=1)})
    res_plunge = calculate_action(r_plunge_req)
    cd_usages = [u for u in res_plunge.damages[0].buff_usages if u.name.startswith('溢彩心念·')]
    assert sum(u.values['crit_damage'] for u in cd_usages) == pytest.approx(expected_plunge_cd + expected_sb_cd)
    assert any(e.key == CLEAR_KEY and e.duration == 0.1 for e in res_plunge.state_events)

    r2 = apply_action_result(r_plunge_req, res_plunge)
    assert r2.equipment_states[XIANYUN_ID].effect(SOURCE).plunge_active is True
    assert r2.equipment_states[XIANYUN_ID].effect(SOURCE).skill_burst_active is True

    # 解除后两个状态均关闭
    r3 = expire_vivid_notions(r2, XIANYUN_ID, 'clear')
    state3 = r3.equipment_states[XIANYUN_ID].effect(SOURCE)
    assert state3.plunge_active is False
    assert state3.skill_burst_active is False


def test_burst_trigger_and_miss_no_clear():
    r_burst = make_request(1, action=xianyun.cast_burst(level=1))
    r1 = apply_action_result(r_burst, calculate_action(r_burst))
    assert r1.equipment_states[XIANYUN_ID].effect(SOURCE).skill_burst_active is True

    # 未命中不产生解除事件
    r_miss = r1.model_copy(update={'action': xianyun.cast_high_plunge(level=1), 'hit_contexts': [HitContext(hit=False)]})
    res_miss = calculate_action(r_miss)
    assert not any(e.key == CLEAR_KEY for e in res_miss.state_events)
